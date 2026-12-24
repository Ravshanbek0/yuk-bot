import { fireEvent, render, screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { I18nProvider } from "../../i18n/I18nProvider";
import type { Lang } from "../../i18n/translate";
import type { Load, LocationRef } from "../../lib/domain";
import { WaybillCard, WaybillSkeleton } from "./WaybillCard";

const place = (slug: string, uz: string, ru: string, en: string): LocationRef => ({
  slug,
  kind: "region_centre",
  country_code: "UZ",
  name_uz: uz,
  name_ru: ru,
  name_en: en,
  latitude: 41,
  longitude: 69,
});

const NOW = new Date("2026-12-24T10:51:56Z");

const load: Load = {
  public_id: "ba0c97ee-53f7-59f8-8444-5f24fce6f9d3",
  origin: place("fergana", "Farg'ona", "Фергана", "Fergana"),
  destination: place("tashkent", "Toshkent", "Ташкент", "Tashkent"),
  cargo_type: "cement",
  weight_tons: "19.40",
  volume_m3: "31.80",
  truck_type: "fura",
  price_amount: "2150000.00",
  price_currency: "UZS",
  price_negotiable: false,
  pickup_date: "2026-12-25",
  posted_at: "2026-12-24T10:40:00Z",
  expires_at: "2026-12-25T10:00:00Z",
  status: "active",
};

function renderCard(props: Partial<Parameters<typeof WaybillCard>[0]> = {}, lang: Lang = "uz") {
  return render(
    <I18nProvider initialLang={lang} scoped>
      <WaybillCard load={load} now={NOW} {...props} />
    </I18nProvider>,
  );
}

describe("WaybillCard", () => {
  it("reads as one sentence to a screen reader and spells the Uzbek letters", () => {
    renderCard();
    const card = screen.getByRole("option");
    expect(card).toHaveAccessibleName(
      /^Fargʻona dan Toshkent ga, Sement, 19,4.t, Fura, 2.150.000.soʻm$/,
    );
    expect(screen.getByTitle("Fargʻona")).toBeInTheDocument();
  });

  it("shows a dash with a spoken reason, never zero, for a missing weight, truck and price", () => {
    renderCard({
      load: {
        ...load,
        weight_tons: null,
        truck_type: null,
        price_amount: null,
        price_currency: null,
      },
    });
    const dashes = screen.getAllByRole("img", { name: "maʼlumot yoʻq" });
    expect(dashes).toHaveLength(3);
    expect(screen.queryByText(/^0/)).toBeNull();
  });

  it("says the price is open to negotiation when that is what the load says", () => {
    renderCard({
      load: { ...load, price_amount: null, price_currency: null, price_negotiable: true },
    });
    expect(screen.getByText("kelishiladi")).toBeInTheDocument();
  });

  it("opens into every field, the stub price and the contact action", () => {
    const onContact = vi.fn();
    renderCard({ selected: true, onContact });
    const card = screen.getByRole("option", { selected: true });
    for (const label of ["Yuk", "Ogʻirlik", "Mashina", "Yuklash", "Hajm", "Holati"]) {
      expect(within(card).getByText(label)).toBeInTheDocument();
    }
    expect(within(card).getByText("ertaga")).toBeInTheDocument();
    expect(within(card).getByText("FAOL")).toBeInTheDocument();
    fireEvent.click(within(card).getByRole("button", { name: /bogʻlanish/ }));
    expect(onContact).toHaveBeenCalledWith(load.public_id);
  });

  it("selects on click and on Enter or Space, but a click on the button does not select", () => {
    const onSelect = vi.fn();
    renderCard({ selected: true, onSelect });
    const card = screen.getByRole("option");
    fireEvent.click(card);
    fireEvent.keyDown(card, { key: "Enter" });
    fireEvent.keyDown(card, { key: " " });
    expect(onSelect).toHaveBeenCalledTimes(3);
    onSelect.mockClear();
    fireEvent.click(within(card).getByRole("button"));
    expect(onSelect).not.toHaveBeenCalled();
  });

  it("uses the language of its surroundings", () => {
    renderCard({}, "ru");
    expect(screen.getByTitle("Фергана")).toBeInTheDocument();
    expect(screen.getByText("Цемент")).toBeInTheDocument();
  });

  it("marks a freshly arrived load and a closed one", () => {
    const { rerender } = renderCard({ fresh: true });
    expect(screen.getByText("YANGI")).toBeInTheDocument();
    rerender(
      <I18nProvider initialLang="uz" scoped>
        <WaybillCard load={{ ...load, status: "expired" }} now={NOW} selected />
      </I18nProvider>,
    );
    expect(screen.getByText("MUDDATI OʻTGAN")).toBeInTheDocument();
  });

  it("has a skeleton with the same structure that is hidden from assistive technology", () => {
    const { container } = render(<WaybillSkeleton />);
    expect(container.querySelector(".wb__strip")).not.toBeNull();
    expect(container.firstElementChild).toHaveAttribute("aria-hidden", "true");
  });
});
