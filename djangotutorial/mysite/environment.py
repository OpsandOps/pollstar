"""Environment label callbacks for Unfold admin header.

Shows a colored badge in the top-right corner to distinguish environments
(e.g. Development, Staging, Production).
"""


def environment_callback(request):
    """Return [label, color_variant] for the environment badge.

    Color variants: info, success, warning, danger.
    """
    return ["Development", "warning"]


def environment_title_prefix_callback(request):
    """Prefix added to the browser <title> tag."""
    return "[DEV]"
