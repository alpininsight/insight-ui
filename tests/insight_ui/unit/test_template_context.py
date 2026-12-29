# SPDX-FileCopyrightText: 2025-2026 Alpin Insight Solutions GmbH & Co. KG
# SPDX-License-Identifier: AGPL-3.0-only
"""Every variable a component template reads must come from its inclusion tag.

An inclusion tag renders its template with only the dict it returns, so a variable the tag does not
provide is always empty. Such typos fail silently (e.g. ``as_row`` instead of
``radio_group_config.as_row`` made the option a no-op), so this test checks all components at once.
"""

import ast
from collections.abc import Callable, Iterable, Iterator
from pathlib import Path
from typing import Any

import pytest
from django.template import Engine, Node, NodeList, engines
from django.template.backends.django import DjangoTemplates
from django.template.base import FilterExpression, TokenType, Variable
from django.template.defaulttags import ForNode, IfNode, TemplateLiteral, WithNode
from django.template.loader_tags import BlockNode, ExtendsNode, IncludeNode
from django.template.smartif import TokenBase
from django.templatetags.i18n import BlockTranslateNode

import insight_ui

TAGS = Path(insight_ui.__file__).parent / "templatetags" / "insight_tags.py"

# Names Django itself provides to every template.
BUILTINS = {"True", "False", "None", "forloop", "block", "csrf_token"}

# Known gaps, each removed with the rebuild that fixes it. Do not add new entries for new components.
KNOWN_GAPS: dict[str, set[str]] = {}

# Parameters a shared partial documents as optional; callers that need them pass them, the others leave them out.
OPTIONAL_INCLUDE_PARAMETERS = {
    # invalid=False only for roles without aria-invalid support, e.g. a plain fieldset.
    "insight_ui/components/_form_field_aria.html": {"invalid"},
}


def inclusion_tags() -> dict[str, tuple[str, set[str]]]:
    """Map each component template to its tag and the context keys the tag returns.

    Returns:
        For each template name, the name of its inclusion tag and the keys of the context it returns.

    """
    functions = {
        node.name: node
        for node in ast.parse(TAGS.read_text(encoding="utf-8")).body
        if isinstance(node, ast.FunctionDef)
    }
    result: dict[str, tuple[str, set[str]]] = {}
    for function in functions.values():
        for decorator in function.decorator_list:
            if isinstance(decorator, ast.Call) and getattr(decorator.func, "attr", "") == "inclusion_tag":
                template = decorator.args[0]
                assert isinstance(template, ast.Constant), f"{function.name} must name its template as a literal"
                assert isinstance(template.value, str), f"{function.name} must name its template as a literal"
                result[template.value] = (function.name, returned_keys(function, functions))
    return result


def returned_keys(function: ast.FunctionDef, functions: dict[str, ast.FunctionDef]) -> set[str]:
    """Return the keys of the dict literals a function returns.

    A returned helper call, e.g. a context shared by two tags, is followed into the helper.

    Args:
        function: The tag or helper function.
        functions: The module's functions by name, to follow returned helper calls.

    Returns:
        The string keys of all returned dict literals.

    """
    keys: set[str] = set()
    for node in own_returns(function):
        value = node.value
        if isinstance(value, ast.Call) and isinstance(value.func, ast.Name) and value.func.id in functions:
            keys |= returned_keys(functions[value.func.id], functions)
            continue
        assert isinstance(value, ast.Dict), f"{function.name} must return a dict literal or a helper that does"
        keys |= {key.value for key in value.keys if isinstance(key, ast.Constant) and isinstance(key.value, str)}
    return keys


def own_returns(function: ast.FunctionDef) -> Iterator[ast.Return]:
    """Yield the return statements of a function, without those of nested functions, e.g. a URL helper.

    Args:
        function: The function whose body is searched.

    Yields:
        Each return statement with a value.

    """
    pending: list[ast.AST] = list(function.body)
    while pending:
        node = pending.pop()
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.Lambda | ast.ClassDef):
            continue
        if isinstance(node, ast.Return) and node.value is not None:
            yield node
        pending.extend(ast.iter_child_nodes(node))


def expression_names(expression: object) -> Iterator[str]:
    """Yield the root names an expression, filter argument or if-condition reads.

    Args:
        expression: A filter expression, variable, template literal or if-condition token.

    Yields:
        The first lookup of each variable read.

    """
    if isinstance(expression, FilterExpression):
        yield from expression_names(expression.var)
        for _func, arguments in expression.filters:
            for is_lookup, argument in arguments:
                if is_lookup:
                    yield from expression_names(argument)
    elif isinstance(expression, Variable) and expression.lookups:
        yield expression.lookups[0]
    elif isinstance(expression, TemplateLiteral):
        yield from expression_names(expression.value)
    elif isinstance(expression, TokenBase):
        for side in ("first", "second"):
            if getattr(expression, side, None) is not None:
                yield from expression_names(getattr(expression, side))


def node_expressions(node: Node) -> Iterator[object]:
    """Yield the expressions stored on a node, also those of custom tags (args, kwargs, ...).

    Args:
        node: The template node.

    Yields:
        The filter expressions and variables among its attributes, lists, tuples and dicts.

    """
    for value in vars(node).values():
        if isinstance(value, FilterExpression | Variable):
            yield value
        elif isinstance(value, list | tuple):
            yield from (item for item in value if isinstance(item, FilterExpression | Variable))
        elif isinstance(value, dict):
            yield from (item for item in value.values() if isinstance(item, FilterExpression | Variable))


def read(expressions: Iterable[object], defined: set[str]) -> Iterator[str]:
    """Yield the names the expressions read that are not defined.

    Args:
        expressions: The expressions to read.
        defined: Names available at this point of the template.

    Yields:
        Each read name missing from defined.

    """
    for expression in expressions:
        yield from (name for name in expression_names(expression) if name not in defined)


def django_engine() -> Engine:
    """Return the engine of the Django template backend.

    Returns:
        The engine the test settings configure.

    """
    backend = engines["django"]
    assert isinstance(backend, DjangoTemplates)
    return backend.engine


def template_nodes(name: str) -> NodeList:
    """Return the parsed nodes of a template.

    Args:
        name: The template name.

    Returns:
        The template's top-level nodes.

    """
    return django_engine().get_template(name).nodelist


# One function per node that creates names or pulls in other templates; every other node is handled
# generically (its expressions are read, its child nodelists walked).
type Blocks = dict[str, NodeList]


def extends_names(node: ExtendsNode, defined: set[str], blocks: Blocks) -> Iterator[str]:
    """Walk the parent template with the child's blocks in place.

    Args:
        node: The extends node of the child template.
        defined: Names available at this point of the template.
        blocks: Block contents that override the parent's blocks.

    Yields:
        The undefined names the parent template reads.

    """
    blocks_of_child = node.nodelist.get_nodes_by_type(BlockNode)
    child_blocks = {block.name: block.nodelist for block in blocks_of_child if isinstance(block, BlockNode)}
    assert isinstance(node.parent_name, FilterExpression)
    yield from undefined_names(template_nodes(node.parent_name.var), defined, {**child_blocks, **blocks})


def block_names(node: BlockNode, defined: set[str], blocks: Blocks) -> Iterator[str]:
    """Walk the block's content, or the child template's version of it.

    Args:
        node: The block node.
        defined: Names available at this point of the template.
        blocks: Block contents of the child templates, by block name.

    Yields:
        The undefined names the block reads.

    """
    yield from undefined_names(blocks.get(node.name, node.nodelist), defined, blocks)


def for_names(node: ForNode, defined: set[str], blocks: Blocks) -> Iterator[str]:
    """The loop variables exist inside the loop only.

    Args:
        node: The for node.
        defined: Names available at this point of the template.
        blocks: Block contents of the child templates, by block name.

    Yields:
        The undefined names the sequence, the loop and its empty branch read.

    """
    loop, empty = node.nodelist_loop, node.nodelist_empty
    assert isinstance(loop, NodeList)
    assert isinstance(empty, NodeList)
    yield from read([node.sequence], defined)
    yield from undefined_names(loop, defined | set(node.loopvars), blocks)
    yield from undefined_names(empty, defined, blocks)


def with_names(node: WithNode, defined: set[str], blocks: Blocks) -> Iterator[str]:
    """The assigned names exist inside the with block only.

    Args:
        node: The with node.
        defined: Names available at this point of the template.
        blocks: Block contents of the child templates, by block name.

    Yields:
        The undefined names the assigned values and the block read.

    """
    yield from read(node.extra_context.values(), defined)
    yield from undefined_names(node.nodelist, defined | set(node.extra_context), blocks)


def blocktranslate_names(node: BlockTranslateNode, defined: set[str], _blocks: Blocks) -> Iterator[str]:
    """Placeholders in the message read the with-names, the counter or the context.

    Args:
        node: The blocktranslate node.
        defined: Names available at this point of the template.

    Yields:
        The undefined names the with-values and the placeholders read.

    """
    yield from read(node.extra_context.values(), defined)
    local = defined | set(node.extra_context) | {node.countervar}
    for token in [*node.singular, *(node.plural or [])]:
        if token.token_type == TokenType.VAR and token.contents not in local:
            yield token.contents


def include_names(node: IncludeNode, defined: set[str], _blocks: Blocks) -> Iterator[str]:
    """An included template sees the context plus its with-names, so it is checked as part of this one.

    A template named by a variable, e.g. an item template the host passes in, is only known at render time:
    the variable must be provided, the template itself is not followed.

    Args:
        node: The include node.
        defined: Names available at this point of the template.

    Yields:
        The undefined names the with-values and the included template read.

    """
    yield from read(node.extra_context.values(), defined)
    name = node.template.var
    if isinstance(name, Variable):
        yield from read([node.template], defined)
        return
    optional = OPTIONAL_INCLUDE_PARAMETERS.get(name, set())
    yield from undefined_names(template_nodes(name), defined | set(node.extra_context) | optional, {})


def if_names(node: IfNode, defined: set[str], blocks: Blocks) -> Iterator[str]:
    """Conditions are not stored as plain expressions, so they are read explicitly.

    Args:
        node: The if node.
        defined: Names available at this point of the template.
        blocks: Block contents of the child templates, by block name.

    Yields:
        The undefined names the conditions and branches read.

    """
    for condition, branch in node.conditions_nodelists:
        yield from read([condition], defined)
        yield from undefined_names(branch, defined, blocks)


def generic_names(node: Node, defined: set[str], blocks: Blocks) -> Iterator[str]:
    """Read every expression stored on the node (custom tags included) and walk its children.

    Args:
        node: Any template node without a dedicated handler.
        defined: Names available at this point of the template.
        blocks: Block contents of the child templates, by block name.

    Yields:
        The undefined names the node and its child nodelists read.

    """
    yield from read(node_expressions(node), defined)
    for attribute in node.child_nodelists:
        yield from undefined_names(getattr(node, attribute, None) or NodeList(), defined, blocks)


# Each handler takes the node type it is registered for.
HANDLERS: dict[type[Node], Callable[[Any, set[str], Blocks], Iterator[str]]] = {
    ExtendsNode: extends_names,
    BlockNode: block_names,
    ForNode: for_names,
    WithNode: with_names,
    BlockTranslateNode: blocktranslate_names,
    IncludeNode: include_names,
    IfNode: if_names,
}


def undefined_names(nodelist: NodeList, defined: set[str], blocks: Blocks) -> Iterator[str]:
    """Yield the names read in a nodelist that are neither in ``defined`` nor created by the template.

    Args:
        nodelist: The nodes to walk.
        defined: Names available at the start of the nodelist.
        blocks: Block contents of the child templates, by block name.

    Yields:
        Each undefined name, once per read.

    """
    for node in nodelist:
        yield from HANDLERS.get(type(node), generic_names)(node, defined, blocks)
        # "{% tag ... as name %}" defines name for the rest of the template.
        targets = (getattr(node, attribute, None) for attribute in ("asvar", "target_var", "varname", "variable"))
        defined = defined | {target for target in targets if isinstance(target, str)}


def missing_names(template_name: str) -> set[str]:
    """Return the names a component template reads that its tag does not provide.

    Args:
        template_name: The component template.

    Returns:
        The names neither the tag's context nor Django provides.

    """
    _, provided = inclusion_tags()[template_name]
    return set(undefined_names(template_nodes(template_name), provided | BUILTINS, {}))


@pytest.mark.parametrize(("template_name", "tag"), [(name, tag) for name, (tag, _) in inclusion_tags().items()])
def test_component_templates_read_only_what_their_tag_provides(template_name: str, tag: str) -> None:
    """A variable the tag does not return is always empty: read it through the tag's context instead.

    Args:
        template_name: The component template.
        tag: The inclusion tag that renders it.

    """
    missing = missing_names(template_name) - KNOWN_GAPS.get(template_name, set())

    assert not missing, f"{template_name} reads {sorted(missing)}, which {{% {tag} %}} does not provide"


@pytest.mark.parametrize("template_name", sorted(KNOWN_GAPS))
def test_known_gaps_are_still_gaps(template_name: str) -> None:
    """Remove an entry from KNOWN_GAPS as soon as the template no longer reads the name.

    Args:
        template_name: A template listed in KNOWN_GAPS.

    """
    assert KNOWN_GAPS[template_name] <= missing_names(template_name), (
        f"{template_name} is fixed; remove it from KNOWN_GAPS"
    )


def test_include_by_variable_reads_the_variable_only() -> None:
    """A template named by a variable is chosen at render time; only the variable has to be provided."""
    nodes = django_engine().from_string("{% include config.item_template %}").nodelist

    assert set(undefined_names(nodes, {"config"}, {})) == set()
    assert set(undefined_names(nodes, set(), {})) == {"config"}


def test_returned_helper_is_followed() -> None:
    """Two tags sharing a context helper provide the helper's keys."""
    source = (
        "def tag(config):\n"
        "    return _context(config)\n"
        "def _context(config):\n"
        "    if config.empty:\n"
        "        return {'config': config}\n"
        "    return {'config': config, 'items': config.items}\n"
    )
    functions = {node.name: node for node in ast.parse(source).body if isinstance(node, ast.FunctionDef)}

    assert returned_keys(functions["tag"], functions) == {"config", "items"}
