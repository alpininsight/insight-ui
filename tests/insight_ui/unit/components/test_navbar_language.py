# SPDX-FileCopyrightText: 2025-2026 Alpin Insight Solutions GmbH & Co. KG
# SPDX-License-Identifier: AGPL-3.0-only
"""Exercise the rendered navbar with Django's unmodified language endpoint."""

from __future__ import annotations

from http import HTTPStatus
from typing import TYPE_CHECKING

from bs4 import BeautifulSoup
from django.http import HttpResponse
from django.template import RequestContext, Template
from django.test import Client, RequestFactory, SimpleTestCase, override_settings
from django.urls import include, path
from django.utils.safestring import mark_safe
from django.utils.translation import override
from django.views.decorators.http import require_GET, require_POST
from insight_ui.configs import NavbarConfig

from tests.soup import attribute, found

if TYPE_CHECKING:
    from django.http import HttpRequest

    # The response type of the test client, known to the type checker only.
    from django.test.client import _MonkeyPatchedWSGIResponse

DETAIL_URL = "/cases/42/?queue=mine&page=2"
ACTION_URL = "/cases/42/actions/"
LANGUAGE_URL = "/i18n/setlang/"


def _navbar_response(request: HttpRequest, *, status: int = HTTPStatus.OK) -> HttpResponse:
    """Render a synthetic host's canonical destination, including override fixtures.

    Args:
        request: The request to the host view.
        status: The HTTP status of the response.

    Returns:
        The page with the navbar and its language selector.

    """
    context = RequestContext(
        request,
        {
            "nav_config": NavbarConfig(show_language_selector=True, hide_login=True),
            "redirect_to": request.GET.get("return_to", DETAIL_URL),
        },
    )
    html = Template("{% load insight_tags %}{% navbar config=nav_config %}").render(context)
    return HttpResponse(html, status=status)


@require_GET
def _detail(request: HttpRequest) -> HttpResponse:
    """Provide a GET destination without an application or database dependency.

    Args:
        request: The GET request.

    Returns:
        The page with the navbar.

    """
    return _navbar_response(request)


@require_POST
def _invalid_action(request: HttpRequest) -> HttpResponse:
    """Represent a rejected host action that renders its normal navigation.

    Args:
        request: The POST request.

    Returns:
        The page with the navbar and status 400.

    """
    return _navbar_response(request, status=HTTPStatus.BAD_REQUEST)


urlpatterns = [
    path("", _detail),
    path("cases/42/", _detail),
    path("cases/42/actions/", _invalid_action),
    path("i18n/", include("django.conf.urls.i18n")),
]


def _language_data(response: _MonkeyPatchedWSGIResponse) -> dict[str, str]:
    """Submit the actual rendered inputs instead of reconstructing host context.

    Args:
        response: A response with the navbar's language form.

    Returns:
        The hidden fields of the form, with German as the chosen language.

    """
    form = BeautifulSoup(response.content, "html.parser").select_one(f'form[action="{LANGUAGE_URL}"]')
    assert form is not None
    data = {attribute(field, "name"): attribute(field, "value") for field in form.select('input[type="hidden"]')}
    return {**data, "language": "de"}


@override_settings(
    ROOT_URLCONF=__name__,
    MIDDLEWARE=[
        "django.contrib.sessions.middleware.SessionMiddleware",
        "django.middleware.locale.LocaleMiddleware",
        "django.middleware.common.CommonMiddleware",
        "django.middleware.csrf.CsrfViewMiddleware",
    ],
)
class TestNavbarLanguage(SimpleTestCase):
    """Keep host return navigation inside Django's CSRF and redirect boundary."""

    def test_language_control_keeps_translated_name_when_visible_text_is_hidden(self) -> None:
        """The explicit current-language name must survive every CSS breakpoint."""
        for language, label in (("de", "Sprache auswählen: Deutsch"), ("en", "Select language: English")):
            with self.subTest(language=language), override_settings(LANGUAGES=[("de", "Deutsch"), ("en", "English")]):
                with override(language):
                    response = _navbar_response(RequestFactory().get(DETAIL_URL))
                soup = BeautifulSoup(response.content, "html.parser")
                button = found(soup.select_one('button[data-insight-dropdown="language-menu"]'))
                assert button["aria-label"] == label
                assert button["type"] == "button"
                assert button.select_one(r"span.lg\:hidden") is not None
                form = found(button.find_parent("form"))
                assert form["method"] == "post"
                assert form["action"] == LANGUAGE_URL
                assert found(form.select_one('input[name="csrfmiddlewaretoken"]'))["value"]
                assert found(form.select_one('input[name="next"]'))["value"] == DETAIL_URL

    def test_language_name_escapes_even_marked_safe_configuration(self) -> None:
        """Language labels remain text in the accessible name and dropdown items."""
        unsafe = 'Deutsch"><img src=x onerror="bad()">'
        with override_settings(LANGUAGES=[("de", mark_safe(unsafe))]), override("de"):  # noqa: S308 - injection fixture.
            response = _navbar_response(RequestFactory().get(DETAIL_URL))
        soup = BeautifulSoup(response.content, "html.parser")
        button = found(soup.select_one('button[data-insight-dropdown="language-menu"]'))
        assert button["aria-label"] == "Sprache auswählen: " + unsafe
        assert soup.find("img") is None
        assert soup.select("[onerror]") == []
        assert found(soup.select_one('button[name="language"]')).get_text(strip=True) == unsafe

    def test_language_not_listed_still_has_action_name(self) -> None:
        """A variant or unlisted current language cannot leave the control unnamed."""
        with override_settings(LANGUAGES=[("en", "English")]), override("de"):
            response = _navbar_response(RequestFactory().get(DETAIL_URL))
        soup = BeautifulSoup(response.content, "html.parser")
        assert found(soup.select_one('[data-insight-dropdown="language-menu"]'))["aria-label"] == "Sprache auswählen"

    def test_language_after_invalid_post_returns_to_get_page(self) -> None:
        """An action Referer must not replace the rendered canonical GET URL."""
        client = Client(enforce_csrf_checks=True)
        initial = client.get(DETAIL_URL)
        rejected = client.post(ACTION_URL, _language_data(initial))
        assert rejected.status_code == HTTPStatus.BAD_REQUEST
        data = _language_data(rejected)
        assert data["next"] == DETAIL_URL

        response = client.post(LANGUAGE_URL, data, HTTP_REFERER=f"http://testserver{ACTION_URL}", follow=True)

        assert response.redirect_chain == [(DETAIL_URL, HTTPStatus.FOUND)]
        assert response.status_code == HTTPStatus.OK
        assert response["Content-Language"] == "de"
        assert client.get(DETAIL_URL)["Content-Language"] == "de"
        assert client.get(ACTION_URL).status_code == HTTPStatus.METHOD_NOT_ALLOWED

    def test_language_rejects_unsafe_rendered_return_urls(self) -> None:
        """Django still rejects foreign hosts and HTTPS downgrades from the form."""
        for return_url in ("https://other.example/path", "//other.example/path", "http://testserver/cases/42/"):
            with self.subTest(return_url=return_url):
                client = Client(enforce_csrf_checks=True)
                initial = client.get("/cases/42/", {"return_to": return_url}, secure=True)
                data = _language_data(initial)
                assert data["next"] == return_url
                response = client.post(
                    LANGUAGE_URL,
                    data,
                    secure=True,
                    HTTP_REFERER=f"https://testserver{DETAIL_URL}",
                )
                assert response.status_code == HTTPStatus.FOUND
                assert response["Location"] == f"https://testserver{DETAIL_URL}"

    def test_language_requires_csrf_and_trusted_origin(self) -> None:
        """Propagating the return URL does not weaken the existing POST checks."""
        client = Client(enforce_csrf_checks=True)
        data = _language_data(client.get(DETAIL_URL))
        assert client.post(LANGUAGE_URL, {"next": data["next"], "language": "de"}).status_code == HTTPStatus.FORBIDDEN
        assert client.post(LANGUAGE_URL, data, HTTP_ORIGIN="https://other.example").status_code == HTTPStatus.FORBIDDEN
