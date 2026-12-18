"""Allow-list HTML sanitizer for lesson text written by teachers.

Lesson theory is shown to students as HTML, so a teacher's text must not be
able to run scripts in students' browsers (stored XSS). Only simple formatting
tags without any attributes are kept; everything else is escaped or dropped.
"""
from html import escape
from html.parser import HTMLParser

ALLOWED_TAGS = {"p", "b", "strong", "i", "em", "u", "code", "pre", "br",
                "ul", "ol", "li", "h3", "h4", "blockquote"}
VOID_TAGS = {"br"}
DROP_CONTENT = {"script", "style", "iframe", "object", "embed", "template"}


class _Sanitizer(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out = []
        self.open = []
        self.skip_depth = 0

    def handle_starttag(self, tag, attrs):
        if tag in DROP_CONTENT:
            self.skip_depth += 1
        elif self.skip_depth == 0 and tag in ALLOWED_TAGS:
            self.out.append(f"<{tag}>")  # attributes are always removed
            if tag not in VOID_TAGS:
                self.open.append(tag)

    def handle_startendtag(self, tag, attrs):
        if self.skip_depth == 0 and tag in VOID_TAGS:
            self.out.append(f"<{tag}>")

    def handle_endtag(self, tag):
        if tag in DROP_CONTENT:
            self.skip_depth = max(0, self.skip_depth - 1)
        elif self.skip_depth == 0 and tag in self.open:
            # close everything opened after this tag, keeping the HTML well formed
            while self.open:
                last = self.open.pop()
                self.out.append(f"</{last}>")
                if last == tag:
                    break

    def handle_data(self, data):
        if self.skip_depth == 0:
            self.out.append(escape(data, quote=False))

    def result(self):
        self.close()
        return "".join(self.out) + "".join(f"</{t}>" for t in reversed(self.open))


def sanitize_html(text):
    parser = _Sanitizer()
    parser.feed(text or "")
    return parser.result()
