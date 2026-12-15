from playwright.sync_api import expect


def check(page, public):
    expect(page.get_by_role("heading", name="Inventario")).to_be_visible()
    expect(page.get_by_role("button", name="Guardar producto")).to_be_visible()
    if public:
        return
    for name, group, stock in [
        ("Cuaderno A4", "Papelería", 18),
        ("Cable USB-C", "Accesorios", 4),
        ("Organizador", "Oficina", 12),
    ]:
        page.get_by_label("Producto", exact=True).fill(name)
        page.get_by_label("Categoría", exact=True).fill(group)
        page.get_by_label("Stock inicial").fill(str(stock))
        page.get_by_role("button", name="Guardar producto").click()
        expect(page.get_by_text(name, exact=True)).to_be_visible()
    row = page.locator("article").filter(has_text="Cable USB-C")
    page.get_by_label("Entrada de Cable USB-C").click()
    expect(row.locator("output")).to_have_text("5")
    expect(row.get_by_text("Reponer")).to_be_visible()
    page.get_by_label("Salida de Cable USB-C").click()
    expect(row.locator("output")).to_have_text("4")
    page.reload()
    expect(row.locator("output")).to_have_text("4")
    page.get_by_label("Buscar").fill("Accesorios")
    expect(page.locator("article")).to_have_count(1)
    page.get_by_label("Buscar").clear()
    expect(page.locator("article")).to_have_count(3)
