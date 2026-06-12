class StatsEntry:
    TYPE_HEADING = "heading1"
    TYPE_HEADING1 = "heading1"
    TYPE_HEADING2 = "heading2"
    TYPE_HEADING3 = "heading3"
    TYPE_HEADING4 = "heading4"
    TYPE_HEADING5 = "heading5"
    TYPE_TABLE = "table"
    TYPE_TEXT = "text"
    TYPE_CODE = "code"

    STATUS_WARNING = "warning"
    STATUS_ERROR = "danger"

    """ wrapper for info on stats page """

    def __init__(self, type, content):
        """
        TYPE_HEADINGx:
            content:str => <hx>content</hx>
        TYPE_TABLE:
            content:list[list[str]] => html table
            content is a list of rows which are each a list of strings
        TYPE_TEXT:
            content:str => <p>content</p>
        TYPE_CODE:
            content:str => <pre>content</pre>
        """
        self.type = type
        self.content = content

    def _html_heading(self):
        level = self.type.replace("heading", "")
        return f"<h{level}>{self.content}</h{level}>"

    def _html_text(self):
        return f"<p>{self.content}</p>"

    def _html_code(self):
        return f"<pre class='text-wrap'>{self.content}</pre>"

    def _html_table(self):
        headers = "".join(
            f"<th>{item}</th>"
            for item in self.content[0]
        )

        rows = "".join(
            "<tr>"
            + "".join(
                (
                    f"<td>{item}</td>"
                    if not isinstance(item, list)
                    else f"<td class='{item[0]}'>{item[1]}</td>"
                )
                for item in row
            )
            + "</tr>"
            for row in self.content[1:]
        )

        return (
            "<table class='table table-striped table-bordered'>"
            f"<thead><tr>{headers}</tr></thead>"
            f"<tbody>{rows}</tbody>"
            "</table>"
        )

    def to_html(self):
        if "heading" in self.type:
            return self._html_heading()
        elif self.type == StatsEntry.TYPE_TEXT:
            return self._html_text()
        elif self.type == StatsEntry.TYPE_CODE:
            return self._html_code()
        elif self.type == StatsEntry.TYPE_TABLE:
            return self._html_table()
        else:
            return f"<p> Unknown type {self.type} </p><p>{self.content}</p>"
    
    @staticmethod
    def generate_link(url, text = None):
        if text is None:
            text = url 

        return f"<a href='{url}'>{text}</a>"