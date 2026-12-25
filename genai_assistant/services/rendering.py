"""
Safe Markdown-to-HTML rendering for LLM outputs.

Uses `markdown` to format headings, lists, code blocks, and tables, followed
by strict `nh3` HTML sanitization so any `<script>`, event handler, or unsafe
URL emitted by an LLM is completely stripped before rendering.
"""

import markdown
import nh3

ALLOWED_TAGS = {
    "h1", "h2", "h3", "h4", "h5", "h6",
    "p", "br", "hr",
    "strong", "b", "em", "i", "code", "pre", "blockquote",
    "ul", "ol", "li",
    "table", "thead", "tbody", "tr", "th", "td",
    "a",
}

ALLOWED_ATTRIBUTES = {
    "a": {"href", "title"},
    "code": {"class"},
}


def render_safe_markdown(text: str) -> str:
    """Convert raw Markdown from an AI provider into XSS-safe HTML."""
    if not text:
        return ""
    raw_html = markdown.markdown(
        text,
        extensions=["fenced_code", "tables", "nl2br"],
    )
    return nh3.clean(
        raw_html,
        tags=ALLOWED_TAGS,
        attributes=ALLOWED_ATTRIBUTES,
        link_rel="noopener noreferrer nofollow",
    )
