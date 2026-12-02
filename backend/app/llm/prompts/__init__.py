"""Prompt profiles. Other modules import only from this package."""

from app.llm.prompts._render import attach_llm_metadata, render_prompt, section_text
from app.llm.prompts.contracts import Profile, RenderedPrompt

__all__ = [
    "Profile",
    "RenderedPrompt",
    "attach_llm_metadata",
    "render_prompt",
    "section_text",
]
