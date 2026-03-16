from typing import List, Dict, Optional
import logging

logger = logging.getLogger(__name__)

class CitationManager:
    """
    Manages URL-to-index mapping for source citations.
    Ensures unique URLs are assigned unique incrementing indices [1, 2, 3...].
    """

    def __init__(self):
        self._url_to_index: Dict[str, int] = {}
        self._index_to_url: Dict[int, str] = {}
        self._url_to_title: Dict[str, str] = {}
        self._next_index = 1

    def register_url(self, url: str, title: Optional[str] = None) -> int:
        """
        Registers a URL and its title, returns its canonical index.
        """
        if not url:
            return 0
            
        if url not in self._url_to_index:
            self._url_to_index[url] = self._next_index
            self._index_to_url[self._next_index] = url
            self._url_to_title[url] = title or url # Fallback to URL if no title
            self._next_index += 1
        elif title and not self._url_to_title.get(url):
            # Update title if it was previously registered without one
            self._url_to_title[url] = title
            
        return self._url_to_index[url]

    def get_url_for_index(self, index: int) -> Optional[str]:
        return self._index_to_url.get(index)

    def get_source_map(self) -> str:
        """
        Returns a formatted string representing the source-to-index mapping
        to be injected into the system prompt.
        """
        if not self._url_to_index:
            return "No sources registered yet. You MUST use 'web_search' or 'extract_web_content' to find sources first."
            
        lines = []
        for url, index in sorted(self._url_to_index.items(), key=lambda x: x[1]):
            title = self._url_to_title.get(url, url)
            lines.append(f"[{index}] {title} ({url})")
        return "\n".join(lines)

    def render_references(self) -> str:
        """
        Generates the 'References' or 'Sources' markdown section for the final response.
        """
        if not self._url_to_index:
            return ""
            
        section = "\n\n---\n### Sources\n"
        for url, index in sorted(self._url_to_index.items(), key=lambda x: x[1]):
            title = self._url_to_title.get(url)
            if not title or title == url:
                # Use a slightly more descriptive label than just domain
                # e.g., domain.com/.../page
                if len(url) > 40:
                    display_url = url.split("//")[-1]
                    if "/" in display_url:
                        domain = display_url.split("/")[0]
                        path = display_url.split("/")[-1]
                        title = f"{domain}/.../{path}"
                    else:
                        title = display_url
                else:
                    title = url.split("//")[-1]
            
            section += f"{index}. [{title}]({url})\n"
        return section

    def clear(self):
        self._url_to_index = {}
        self._index_to_url = {}
        self._url_to_title = {}
        self._next_index = 1
