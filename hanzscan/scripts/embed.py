"""Generate embedded page from the same standalone browser files."""
from pathlib import Path
Import("env")
root = Path(env.subst("$PROJECT_DIR"))
html = (root / "web/index.html").read_text(encoding="utf-8")
js = (root / "web/geometry.js").read_text(encoding="utf-8")
marker = '<script src="geometry.js"></script>'
assert html.count(marker) == 1
html = html.replace(marker, "<script>\n" + js + "\n</script>")
assert ')HANZPAGE"' not in html
(root / "include/web_page.h").write_text(
    '#pragma once\n#include <Arduino.h>\nstatic const char WEB_PAGE[] PROGMEM = R"HANZPAGE('
    + html + ')HANZPAGE";\n', encoding="utf-8")
