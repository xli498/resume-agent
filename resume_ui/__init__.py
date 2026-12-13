"""Self-contained workbench. Never load fonts, scripts or styles from third parties."""
from importlib.resources import files


def page(*, persistent: bool = False) -> str:
    def read(name: str) -> str:
        return files(__package__).joinpath(name).read_text(encoding="utf-8")

    return (read("index.html")
            .replace("<!--STYLE-->", "<style>" + read("style.css") + "</style>")
            .replace("<!--ART-->", read("flight.svg"))
            .replace("<!--SCRIPT-->", "<script>" + read("app.js") + "</script>")
            .replace("{{privacy}}", "此服务会将简历事实和回答保存在服务器的 SQLite 数据库中，请先脱敏。"
                     if persistent else "本机处理，材料仅暂存在服务内存中。刷新页面后需重新填写。"))
