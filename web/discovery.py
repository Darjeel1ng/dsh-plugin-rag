"""Focus natural-language plugin requests on their stated capability at search time."""
import re

from hybridlib import HybridSearcher


REQUEST = re.compile(
    r"^(?:please\s+)?(?:(?:i (?:want|need)(?: to find)?|i(?:'m| am) looking for|"
    r"find(?: me)?|recommend(?: me)?|is there) (?:an? |any )?|(?:which|what) )"
    r"(?:dsh )?(?:plugins?|extensions?)\s+"
    r"(?:(?:that|which)\s+)?(?:can\s+|(?:lets?|allows?|enables?) "
    r"(?:dsh|me|us|the agent) (?:to )?|for\s+|to\s+)?(?P<task>.+)$",
    re.IGNORECASE | re.DOTALL,
)


class WebSearcher(HybridSearcher):
    def search(self, query, return_timings=False):
        match = REQUEST.match(query.strip())
        task = match["task"].strip(" .?!") if match else ""
        return super().search(task or query, return_timings=return_timings)
