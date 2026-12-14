# SPDX-FileCopyrightText: 2025-2026 Alpin Insight Solutions GmbH & Co. KG
# SPDX-License-Identifier: AGPL-3.0-only
"""Management command to scaffold a new UI component in insight_ui/."""

from __future__ import annotations

import ast
import keyword
import re
import subprocess  # nosec B404
import symtable
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

from django.core.management.base import BaseCommand, CommandError

if TYPE_CHECKING:
    from argparse import ArgumentParser

# Category mapping to section headers in insight_tags.py
CATEGORY_TO_SECTION = {
    "layout": "Layout Tags",
    "navigation": "Navigation Tags",
    "input": "Input Tags",
    "popup": "Popup Tags",
    "util": "Util Tags",
    "list": "List Tags",
    "filter": "Filter Tags",
    "card": "Card Tags",
    "form": "Form Tags",
}

CATEGORIES = list(CATEGORY_TO_SECTION.keys())

# Category mapping to config files
CATEGORY_TO_CONFIG_FILE = {
    "layout": "layout.py",
    "navigation": "navigation.py",
    "input": "input.py",
    "popup": "popup.py",
    "util": "utils.py",
    "list": "list.py",
    "filter": "filter.py",
    "card": "card.py",
    "form": "forms.py",
}

# Category mapping to __all__ section comments in configs/__init__.py
CATEGORY_TO_INIT_SECTION = {
    "layout": "# Layout",
    "navigation": "# Navigation",
    "input": "# Inputs",
    "popup": "# Popups",
    "util": "# Utils",
    "list": "# Lists",
    "filter": "# Filters",
    "card": "# Cards",
    "form": "# Forms",
}

COMPONENT_NAME_PATTERN = re.compile(r"^[a-zA-Z][a-zA-Z0-9 ]*$")


@dataclass
class ComponentNames:
    """Derived names for a component in various naming conventions."""

    name: str
    slug: str
    class_name: str
    js_slug: str
    config_class_name: str


class Command(BaseCommand):
    """Create boilerplate code for a new UI component in insight_ui/."""

    help = (
        "Creates boilerplate for a new component: config dataclass, template, inclusion tag, and optional JavaScript."
    )
    requires_system_checks = ()

    def add_arguments(self, parser: ArgumentParser) -> None:
        """Add command arguments.

        Args:
            parser: The parser of the command.

        """
        parser.add_argument("--name", type=str, help="Component name in Title Case (e.g., 'My Component')")
        parser.add_argument("--category", type=str, choices=CATEGORIES, help="Component category")
        javascript = parser.add_mutually_exclusive_group()
        javascript.add_argument("--js", action="store_true", default=None, help="Create a JavaScript skeleton")
        javascript.add_argument("--no-js", action="store_false", dest="js", help="Generate without JavaScript")
        parser.add_argument("--dry-run", action="store_true", help="Validate and list changes without writing")

    def _get_validated_name(self, name: str | None) -> str | None:
        """Get and validate component name from option or user input.

        Args:
            name: The --name option; asks for the name when empty.

        Returns:
            The component name.

        Raises:
            CommandError: If the name is empty or contains characters other than letters, digits and spaces.

        """
        if not name:
            name = input("Enter component name (Title Case, e.g., 'My Component'): ").strip()

        if not name:
            message = "Component name is required."
            raise CommandError(message)

        if not COMPONENT_NAME_PATTERN.match(name):
            message = "Component name must start with a letter and contain only letters, numbers, and spaces."
            raise CommandError(message)

        return name

    def _get_category(self, category: str | None) -> str | None:
        """Get category from option or user input.

        Args:
            category: The --category option; asks for the category when empty.

        Returns:
            The category.

        Raises:
            CommandError: If the entered number or name is not a category.

        """
        if category:
            return category

        self.stdout.write("\nAvailable categories:")
        for i, cat in enumerate(CATEGORIES, 1):
            self.stdout.write(f"  {i}. {cat}")
        choice = input("\nEnter category number or name: ").strip()

        if choice.isdigit():
            idx = int(choice) - 1
            if 0 <= idx < len(CATEGORIES):
                return CATEGORIES[idx]
            message = "Invalid category number."
            raise CommandError(message)

        if choice.lower() in CATEGORIES:
            return choice.lower()

        message = f"Invalid category: {choice}"
        raise CommandError(message)

    def _should_create_js(self, js_option: bool | None) -> bool:
        """Determine if JavaScript file should be created.

        Args:
            js_option: The --js / --no-js option; asks when None.

        Returns:
            Whether to create a JavaScript file.

        """
        if js_option is not None:
            return js_option
        js_choice = input("\nDoes this component need JavaScript? [y/N]: ").strip().lower()
        return js_choice in ("y", "yes", "j", "ja")

    def _derive_names(self, name: str) -> ComponentNames:
        """Derive all name variants from the component name.

        Args:
            name: The component name in Title Case.

        Returns:
            The slug, class, JavaScript and Config names.

        """
        words = re.findall(r"[a-zA-Z0-9]+", name)
        slug = "_".join(word.lower() for word in words)
        class_name = "".join(word[:1].upper() + word[1:] for word in words)
        return ComponentNames(
            name=name,
            slug=slug,
            class_name=class_name,
            js_slug=slug.replace("_", "-"),
            config_class_name=f"{class_name}Config",
        )

    def handle(self, *_args: Any, **options: Any) -> None:  # noqa: ANN401
        """Execute the command to scaffold a new UI component.

        Args:
            **options: The parsed command options.

        """
        name = self._get_validated_name(options.get("name"))
        if not name:
            return

        category = self._get_category(options.get("category"))
        if not category:
            return

        needs_js = self._should_create_js(options.get("js"))
        names = self._derive_names(name)
        git_user = self._get_git_username()

        self.stdout.write(f"\nCreating component '{name}'...")
        self.stdout.write(f"  Slug: {names.slug}")
        self.stdout.write(f"  Category: {category}")
        self.stdout.write(f"  JavaScript: {'yes' if needs_js else 'no'}")
        self.stdout.write(f"  Author: {git_user}")

        # insight_ui/ package path
        ui_path = Path(__file__).resolve().parent.parent.parent.parent / "insight_ui"
        self._scaffold_component(ui_path, names, category, needs_js, git_user, dry_run=options["dry_run"])

    def _scaffold_component(  # noqa: PLR0913 - one explicit generation request
        self,
        ui_path: Path,
        names: ComponentNames,
        category: str,
        needs_js: bool,
        git_user: str,
        *,
        dry_run: bool = False,
    ) -> None:
        """Validate the complete scaffold before writing any package files.

        Args:
            ui_path: The insight_ui package directory.
            names: The derived component names.
            category: The component category.
            needs_js: Whether to create a JavaScript file.
            git_user: Author for the TODO comments.
            dry_run: List the planned files instead of writing them.

        Raises:
            CommandError: If the component collides with existing code or a generated Python file does not parse.

        """
        self._source_root = ui_path.parent.resolve()
        self._originals: dict[Path, bytes | None] = {}
        self._pending_writes: dict[Path, str] = {}
        self._validate_new_component(ui_path, names, category)
        if needs_js and names.class_name == "WeakMap":
            message = "Choose a JavaScript name that does not shadow the scaffold's WeakMap dependency."
            raise CommandError(message)
        # 1. Create HTML template
        self._create_template(ui_path, names.slug, names.name, needs_js=needs_js)

        # 2. Create config dataclass
        self._create_config_dataclass(ui_path, names.config_class_name, names.slug, category, names.name, git_user)

        # 3. Add inclusion tag to insight_tags.py
        self._add_inclusion_tag(ui_path, names.slug, category, names.name, names.config_class_name)

        # 4. Create JavaScript file if requested
        if needs_js:
            self._create_javascript(ui_path, names.js_slug, names.class_name, names.slug, git_user)

        for path, content in self._pending_writes.items():
            if path.suffix == ".py":
                try:
                    ast.parse(content, filename=str(path))
                except SyntaxError as exc:
                    message = f"Invalid generated Python; no files written: {exc}"
                    raise CommandError(message) from exc
        if dry_run:
            for path in self._pending_writes:
                self.stdout.write(path.relative_to(ui_path.parent).as_posix())
            self.stdout.write("Dry-run complete; no files written.")
            return
        self._apply_scaffold()
        self._print_success(names, category, needs_js)

    def _apply_scaffold(self) -> None:
        """Restore previous contents on reported write failures, including truncation.

        Raises:
            CommandError: If a write fails, after rolling back; it names the files that need manual recovery.

        """
        for path in self._originals:
            self._assert_unchanged(path)
        written = []
        writing = None
        try:
            for path, content in self._pending_writes.items():
                self._assert_unchanged(path)
                written.append(path)
                writing = path
                # LF on every platform: the rollback compares the written bytes with the plan.
                path.write_text(content, encoding="utf-8", newline="\n")
                writing = None
        except (OSError, CommandError) as exc:
            failed = []
            for path in reversed(written):
                original = self._originals[path]
                try:
                    self._validate_path(path)
                    if path != writing and path.read_bytes() != self._pending_writes[path].encode("utf-8"):
                        failed.append(str(path))
                        continue
                    if original is None:
                        path.unlink(missing_ok=True)
                    else:
                        path.write_bytes(original)
                except (OSError, CommandError):
                    failed.append(str(path))
            detail = f"Manual recovery required: {', '.join(failed)}" if failed else "Changes rolled back"
            message = f"Scaffold write failed. {detail}: {exc}"
            raise CommandError(message) from exc

    def _validate_path(self, path: Path) -> None:
        """Reject redirected source files and targets outside this checkout.

        Args:
            path: The file to read or write.

        Raises:
            CommandError: If the path leaves the checkout or passes through a symlink.

        """
        if not path.is_relative_to(self._source_root) or not path.resolve().is_relative_to(self._source_root):
            message = f"Scaffold path escapes the source checkout: {path}"
            raise CommandError(message)
        for part in (path, *path.parents):
            if part == self._source_root:
                break
            if part.is_symlink():
                message = f"Scaffold path must not use symlinks: {path}"
                raise CommandError(message)

    def _snapshot(self, path: Path) -> bytes | None:
        """Capture each planning input once, before deriving replacement content.

        Args:
            path: The file to capture.

        Returns:
            The contents from the first capture, or None if the file did not exist.

        """
        self._validate_path(path)
        if path not in self._originals:
            self._originals[path] = path.read_bytes() if path.exists() else None
        return self._originals[path]

    def _assert_unchanged(self, path: Path) -> None:
        """Do not overwrite changes made after the plan was prepared.

        Args:
            path: A file captured during planning.

        Raises:
            CommandError: If the file changed since it was captured.

        """
        self._validate_path(path)
        current = path.read_bytes() if path.exists() else None
        if current != self._originals[path]:
            message = f"{path} changed after planning; refusing to overwrite it."
            raise CommandError(message)

    @staticmethod
    def _module_bindings(source: str, path: Path) -> set[str]:
        """Include imports, assignments and definitions, not only function names.

        Args:
            source: The module source.
            path: The module path, for error messages.

        Returns:
            The names bound at module level.

        """
        table = symtable.symtable(source, str(path), "exec")
        return {symbol.get_name() for symbol in table.get_symbols() if symbol.is_assigned() or symbol.is_imported()}

    def _validate_new_component(self, ui_path: Path, names: ComponentNames, category: str) -> None:
        """Reject collisions and incomplete source checkouts before planning.

        Args:
            ui_path: The insight_ui package directory.
            names: The derived component names.
            category: The component category.

        Raises:
            CommandError: If the category or name is unusable, the component exists or the checkout is incomplete.

        """
        if category not in CATEGORY_TO_CONFIG_FILE or keyword.iskeyword(names.slug):
            message = "Choose a supported category and a non-keyword component name."
            raise CommandError(message)
        paths = (
            ui_path / "templates/insight_ui/components" / f"{names.slug}.html",
            ui_path / "static/insight_ui/js" / f"insight-ui-{names.js_slug}.js",
        )
        if any(self._snapshot(path) is not None for path in paths):
            message = f"Component {names.slug!r} already exists; no files written."
            raise CommandError(message)
        tags = ui_path / "templatetags/insight_tags.py"
        try:
            source = self._read_file(tags)
            configs = self._read_file(ui_path / "configs/__init__.py")
        except OSError as exc:
            message = f"Incomplete source checkout: {exc}"
            raise CommandError(message) from exc
        if names.slug in self._module_bindings(source, tags) or re.search(
            rf"\b{re.escape(names.config_class_name)}\b", configs
        ):
            message = f"Component {names.slug!r} already exists; no files written."
            raise CommandError(message)
        if self._find_category_section_end(source, category) is None:
            message = f"Cannot find the {category} tag section; no files written."
            raise CommandError(message)

    def _print_success(self, names: ComponentNames, category: str, needs_js: bool) -> None:
        """Print success message and next steps.

        Args:
            names: The derived component names.
            category: The component category.
            needs_js: Whether a JavaScript file was created.

        """
        self.stdout.write(self.style.SUCCESS(f"\nComponent '{names.name}' created successfully!"))
        self.stdout.write("\nNext steps:")
        self.stdout.write(f"  1. Edit the template: insight_ui/templates/insight_ui/components/{names.slug}.html")
        self.stdout.write(f"  2. Add fields to the config: insight_ui/configs/{CATEGORY_TO_CONFIG_FILE[category]}")
        if needs_js:
            self.stdout.write(
                f"  3. Edit the JavaScript: insight_ui/static/insight_ui/js/insight-ui-{names.js_slug}.js"
            )
            self.stdout.write("  4. Register the class in insight-ui-init.js")
        self.stdout.write("  Add component render/behavior tests before opening a PR.")
        self.stdout.write("\n  Preview: uv run python manage.py runserver 127.0.0.1:8000")
        self.stdout.write(
            f"  Add {names.config_class_name} to devtools/views.py and its tag to "
            "devtools/templates/devtools/playground.html."
        )

    def _find_category_section_end(self, content: str, category: str) -> int | None:
        """Find the end position of a category section in insight_tags.py.

        Args:
            content: The source of insight_tags.py.
            category: The component category.

        Returns:
            The position where the next section starts or the file ends, or None without the section.

        """
        section_header = CATEGORY_TO_SECTION[category]
        section_pattern = rf"#\s*=+\s*\n#\s*\n#\s+{re.escape(section_header)}\s*\n#\s*\n#\s*=+"
        match = re.search(section_pattern, content, re.IGNORECASE)

        if not match:
            return None

        next_section_pattern = r"#\s*=+\s*\n#\s*\n#\s+\w+.*Tags\s*\n#\s*\n#\s*=+"
        remaining = content[match.end() :]
        next_match = re.search(next_section_pattern, remaining)

        if next_match:
            return match.end() + next_match.start()
        return len(content)

    def _read_file(self, file_path: Path) -> str:
        """Read file contents with error handling.

        Args:
            file_path: The file to read.

        Returns:
            The planned content if the file is already staged, otherwise its contents.

        Raises:
            CommandError: If the file is missing or cannot be read.

        """
        if file_path in self._pending_writes:
            return self._pending_writes[file_path]
        try:
            original = self._snapshot(file_path)
        except OSError as exc:
            message = f"Cannot read {file_path}; no files written: {exc}"
            raise CommandError(message) from exc
        if original is None:
            message = f"Cannot read {file_path}; no files written: the file does not exist."
            raise CommandError(message)
        return original.decode("utf-8")

    def _write_file(self, file_path: Path, content: str) -> bool:
        """Stage content until every generated Python file has been validated.

        Args:
            file_path: The file to write.
            content: The new content.

        Returns:
            Always True: the write is staged.

        """
        self._snapshot(file_path)
        self._pending_writes[file_path] = content
        return True

    def _get_git_username(self) -> str:
        """Get the Git username from the local or global config.

        Returns:
            The user.name setting, or "Unknown" without Git or without the setting.

        """
        try:
            result = subprocess.run(
                ["git", "config", "user.name"],  # noqa: S607  # nosec B603, B607
                capture_output=True,
                text=True,
                check=False,
            )
            if result.returncode == 0 and result.stdout.strip():
                return result.stdout.strip()
        except FileNotFoundError:
            pass
        return "Unknown"

    def _add_config_import(self, content: str, config_class_name: str) -> str:
        """Add a config class to the parenthesized insight_ui.configs import block.

        Args:
            content: The source of insight_tags.py.
            config_class_name: The class to import.

        Returns:
            The source with the class in the sorted import block; unchanged if it is already imported.

        Raises:
            CommandError: If the import block is missing.

        """
        if re.search(rf"^\s+{re.escape(config_class_name)},$", content, re.MULTILINE):
            return content

        import_pattern = r"(from insight_ui\.configs import \(\n)((?:\s+\w+,\n)+)"
        match = re.search(import_pattern, content)
        if not match:
            message = "Cannot find the Config imports in insight_tags.py; no files written."
            raise CommandError(message)

        imports = match.group(2).splitlines()
        imports.append(f"    {config_class_name},")
        imports = sorted(set(imports), key=str.lower)
        replacement = match.group(1) + "\n".join(imports) + "\n"
        return content[: match.start()] + replacement + content[match.end() :]

    def _create_template(self, ui_path: Path, slug: str, name: str, *, needs_js: bool) -> None:
        """Create the HTML template file for the component.

        Args:
            ui_path: The insight_ui package directory.
            slug: The component slug.
            name: The component name.
            needs_js: Whether to add the data attribute the JavaScript class looks for.

        """
        template_dir = ui_path / "templates" / "insight_ui" / "components"
        template_path = template_dir / f"{slug}.html"

        if template_path.exists():
            self.stdout.write(f"  [SKIP] Template {slug}.html already exists")
            return

        container_classes = " ".join(
            (
                "bg-insight-surface",
                "border-insight-surface",
                "rounded-insight-surface",
                "border",
                "p-4",
                "text-insight-headline",
            )
        )
        js_attribute = f" data-insight-{slug.replace('_', '-')}" if needs_js else ""
        template_content = f"""{{% load insight_tags i18n %}}

{{# {name}: replace the placeholder and add behavior tests. #}}
<div{{% if {slug}_config.tag_id %}} id="{{{{ {slug}_config.tag_id }}}}"{{% endif %}}
     class="{container_classes}"{js_attribute}>
    <p class="text-insight-body">{{% translate "{name} component placeholder" %}}</p>
</div>
"""
        if self._write_file(template_path, template_content):
            self.stdout.write(f"  [PLAN] Create template {slug}.html")

    def _add_inclusion_tag(self, ui_path: Path, slug: str, category: str, name: str, config_class_name: str) -> None:
        """Add inclusion tag to insight_tags.py.

        Args:
            ui_path: The insight_ui package directory.
            slug: The component slug, also the tag name.
            category: The component category; the tag goes to the end of its section.
            name: The component name.
            config_class_name: The Config class of the tag.

        """
        file_path = ui_path / "templatetags" / "insight_tags.py"
        content = self._read_file(file_path)
        if content is None:
            return

        if f"def {slug}(" in content:
            self.stdout.write(f"  [SKIP] Inclusion tag {slug} already exists")
            return

        content = self._add_config_import(content, config_class_name)
        section_end = self._find_category_section_end(content, category)

        if section_end is None:
            self.stderr.write(
                self.style.WARNING(f"  [WARN] Could not find category section for {category} in insight_tags.py")
            )
            return

        new_tag = f'''@register.inclusion_tag("insight_ui/components/{slug}.html")
def {slug}(  # noqa: DOC101, DOC103, DOC201
    config: {config_class_name} | None = None, *, tag_id: str | Unset = UNSET
) -> dict[str, Any]:
    """Render the {name.lower()} component."""
    config = build_config({config_class_name}, config, tag_id=tag_id)
    return {{"{slug}_config": config}}


'''
        new_content = content[:section_end] + new_tag + content[section_end:]
        if self._write_file(file_path, new_content):
            self.stdout.write(f"  [PLAN] Add {slug} inclusion tag to insight_tags.py")

    def _create_javascript(self, ui_path: Path, js_slug: str, class_name: str, slug: str, git_user: str) -> None:
        """Create the JavaScript file with class boilerplate.

        Args:
            ui_path: The insight_ui package directory.
            js_slug: The component slug with hyphens.
            class_name: The JavaScript class name.
            slug: The component slug.
            git_user: Author for the TODO comment.

        """
        js_dir = ui_path / "static" / "insight_ui" / "js"
        js_path = js_dir / f"insight-ui-{js_slug}.js"

        if js_path.exists():
            self.stdout.write(f"  [SKIP] JavaScript file insight-ui-{js_slug}.js already exists")
            return

        data_attr = f"data-insight-{js_slug}"
        slug_readable = slug.replace("_", " ")

        js_content = f"""// SPDX-FileCopyrightText: 2025-2026 Alpin Insight Solutions GmbH & Co. KG
// SPDX-License-Identifier: AGPL-3.0-only
export class {class_name} {{
    static instances = new WeakMap();

    constructor(element) {{
        if ({class_name}.instances.has(element)) {{
            debugLog("Element already instantiated: ", element);
            return {class_name}.instances.get(element);
        }}

        this.element = element;
        this.boundHandlers = [];

        this.bindEvents();

        this.element.__insightInstance = this;
        {class_name}.instances.set(element, this);

        debugLog("New {slug_readable} created: ", this.element);
    }}

    bindEvents() {{
        // TODO({git_user}): Add event listeners here
    }}

    destroy() {{
        debugLog("Destroy {slug_readable}: ", this.element);

        this.boundHandlers.forEach(({{ element, type, handler }}) => {{
            element.removeEventListener(type, handler);
        }});
        this.boundHandlers = [];

        {class_name}.instances.delete(this.element);
        delete this.element.__insightInstance;

        this.element = null;
    }}

    static initAll() {{
        document.querySelectorAll("[{data_attr}]").forEach(el => new {class_name}(el));
    }}
}}
"""
        if self._write_file(js_path, js_content):
            self.stdout.write(f"  [PLAN] Create JavaScript file insight-ui-{js_slug}.js")

    def _create_config_dataclass(  # noqa: PLR0913, PLR0917
        self, ui_path: Path, config_class_name: str, slug: str, category: str, name: str, git_user: str
    ) -> None:
        """Create config dataclass in the appropriate config file and update __init__.py.

        Args:
            ui_path: The insight_ui package directory.
            config_class_name: The Config class name.
            slug: The component slug.
            category: The component category; it selects the config module.
            name: The component name.
            git_user: Author for the TODO comment.

        Raises:
            CommandError: If the class exists or the config module lacks the dataclasses.field import.

        """
        config_file = CATEGORY_TO_CONFIG_FILE[category]
        file_path = ui_path / "configs" / config_file
        content = self._read_file(file_path)
        if content is None:
            return

        if config_class_name in self._module_bindings(content, file_path):
            message = f"Config class {config_class_name} already exists in {config_file}; no files written."
            raise CommandError(message)

        field_name = next(
            (
                alias.asname or alias.name
                for node in ast.parse(content).body
                if isinstance(node, ast.ImportFrom) and node.module == "dataclasses"
                for alias in node.names
                if alias.name == "field"
            ),
            None,
        )
        if field_name is None:
            message = f"Missing dataclasses.field import in {config_file}; no files written."
            raise CommandError(message)
        new_class = f'''

@dataclass(kw_only=True)
class {config_class_name}:
    """Configuration for the {slug.replace("_", " ")} component.

    Renders a {name.lower()} element.

    Attributes:
        tag_id: Unique ID for JavaScript/CSS targeting.

    """

    __example__ = """
        {config_class_name}(
            tag_id="{slug}-1",
        )
        """

    # TODO({git_user}): Add component-specific configuration fields
    tag_id: str = {field_name}(default="", metadata={{"doc": _("Unique ID for JavaScript/CSS targeting.")}})
'''
        new_content = content.rstrip() + new_class + "\n"
        if self._write_file(file_path, new_content):
            self.stdout.write(f"  [PLAN] Add {config_class_name} to configs/{config_file}")

        self._add_config_to_init(ui_path, config_class_name, config_file, category)

    def _add_config_to_init(self, ui_path: Path, config_class_name: str, config_file: str, category: str) -> None:
        """Add config class to configs/__init__.py imports and __all__.

        Args:
            ui_path: The insight_ui package directory.
            config_class_name: The Config class name.
            config_file: The config module file name.
            category: The component category; it selects the __all__ section.

        Raises:
            CommandError: If configs/__init__.py does not import from the config module.

        """
        init_path = ui_path / "configs" / "__init__.py"
        content = self._read_file(init_path)
        if content is None:
            return

        if config_class_name in content:
            self.stdout.write(f"  [SKIP] {config_class_name} already in configs/__init__.py")
            return

        module_name = config_file.replace(".py", "")

        # Add to import statement
        import_pattern = rf"(from insight_ui\.configs\.{module_name} import \(\n)((?:\s+\w+,\n)*)"
        import_match = re.search(import_pattern, content)

        if import_match:
            import_end = import_match.end()
            new_import_line = f"    {config_class_name},\n"
            content = content[:import_end] + new_import_line + content[import_end:]
        else:
            single_import_pattern = rf"from insight_ui\.configs\.{module_name} import (\w+(?:,\s*\w+)*)"
            single_match = re.search(single_import_pattern, content)
            if single_match:
                old_import = single_match.group(0)
                imports = single_match.group(1).split(",")
                imports = [i.strip() for i in imports]
                imports.append(config_class_name)
                imports.sort()
                new_import = f"from insight_ui.configs.{module_name} import (\n"
                for imp in imports:
                    new_import += f"    {imp},\n"
                new_import += ")"
                content = content.replace(old_import, new_import)
            else:
                message = f"Cannot find public Config imports for {module_name}; no files written."
                raise CommandError(message)

        # Add to __all__ list
        section_comment = CATEGORY_TO_INIT_SECTION.get(category, f"# {category.title()}")
        all_section_pattern = rf'({re.escape(section_comment)}\n)((?:\s+"[^"]+",\n)*)'
        all_match = re.search(all_section_pattern, content)

        if all_match:
            section_end = all_match.end()
            new_all_entry = f'    "{config_class_name}",\n'
            content = content[:section_end] + new_all_entry + content[section_end:]
        else:
            all_end_pattern = r"(\])\s*$"
            all_end_match = re.search(all_end_pattern, content)
            if all_end_match:
                insert_pos = all_end_match.start()
                new_all_entry = f'    # {category.title()}\n    "{config_class_name}",\n'
                content = content[:insert_pos] + new_all_entry + content[insert_pos:]

        if self._write_file(init_path, content):
            self.stdout.write(f"  [PLAN] Add {config_class_name} to configs/__init__.py")
