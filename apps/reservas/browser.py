from playwright.sync_api import expect


def check(page, public):
    expect(page.get_by_role("heading", name="Reserva una sala")).to_be_visible()
    expect(page.get_by_role("button", name="Reservar sala")).to_be_visible()
    if public:
        return
    for alias, room, hour in [
        ("Gaviota", "Cedro", "9"),
        ("Amapola", "Pino", "11"),
        ("Canela", "Olivo", "14"),
    ]:
        page.get_by_label("Sala", exact=True).select_option(room)
        page.get_by_label("Horario").select_option(hour)
        page.get_by_label("Alias").fill(alias)
        page.get_by_role("button", name="Reservar sala").click()
        expect(page.get_by_text(alias, exact=True)).to_be_visible()
    page.reload()
    expect(page.locator("article")).to_have_count(3)
    expect(page.locator('option[value="9"]')).to_have_count(0)
    page.get_by_role("button", name="Cancelar").first.click()
    expect(page.locator("article")).to_have_count(2)
    expect(page.locator('option[value="9"]')).to_have_count(1)
