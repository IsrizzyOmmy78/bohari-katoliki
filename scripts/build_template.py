from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "bohari_katoliki_wauzaji.html"
TEMPLATES_DIR = ROOT / "templates"
OUT = TEMPLATES_DIR / "index.html"


def replace_between(text, start_marker, end_marker, replacement):
    start = text.index(start_marker)
    end = text.index(end_marker, start)
    return text[:start] + replacement + text[end:]


def main():
    html = SOURCE.read_text(encoding="utf-8")

    products_snippet = (
        "const products = {{ products_json|safe }};\n"
        "const statues = [];\n"
        "function renderStatues(){return '<div class=\"empty\">'+"
        "(language==='sw'?'Hakuna sanamu kwa sasa.':'No statues for now.')+"
        "'</div>';}\n"
    )
    html = replace_between(html, "const products=[", "function heroGo(d)", products_snippet)

    teams_snippet = (
        "const TEAMS = {{ teams_json|safe }}, TIMG = {{ team_images_json|safe }};\n"
    )
    html = replace_between(html, "const TEAMS=", "const REL=", teams_snippet)

    bundles_snippet = "const B = {{ bundles_json|safe }};\n"
    html = replace_between(html, "const B=[", "const P=id=>products.find", bundles_snippet)

    html = html.replace("255714840566", "{{ whatsapp_number }}")

    css = (ROOT / "scripts" / "integration.css").read_text(encoding="utf-8")
    html = html.replace(
        '<span class="desktop-label">Sign in</span>',
        '<span class="desktop-label" id="signLabel">Sign in</span>'
    )
    html = html.replace(
        '<span class="cart-label">Kikapu</span>',
        '<span class="cart-label" id="cartLabel">Kikapu</span>'
    )
    html = html.replace(
        '<button id="openDots" aria-label="More"',
        '<div class="lang-switch" id="langSwitch" aria-label="Language"><button type="button" data-lang="sw" class="active">SW</button><button type="button" data-lang="en">EN</button></div><button id="openDots" aria-label="More"'
    )
    html = html.replace(
        'Sera ya Faragha</a></div></footer>',
        'Sera ya Faragha</a><a href="/dashboard/" id="adminGate" title="Admin dashboard">Admin</a></div></footer>'
    )
    js = (ROOT / "scripts" / "integration.js").read_text(encoding="utf-8")
    injection = (
        "\n<style>\n" + css + "\n</style>\n"
        "<script>\n" + js + "\n</script>\n"
    )
    body_close = html.rindex("</body>")
    html = html[:body_close] + injection + html[body_close:]

    TEMPLATES_DIR.mkdir(parents=True, exist_ok=True)
    OUT.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT} ({len(html):,} chars)")


if __name__ == "__main__":
    main()
