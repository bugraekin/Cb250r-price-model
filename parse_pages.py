"""
Kaydedilmiş sahibinden.com liste sayfalarını (HTML) okuyup tek bir CSV'ye çevirir.
İnternete bağlanmaz, sadece klasördeki dosyaları okur.

Kullanım:
    pip install beautifulsoup4
    python parse_pages.py sayfalar/ cb250r.csv
"""
import csv
import sys
from pathlib import Path

from bs4 import BeautifulSoup

COLUMNS = ["ilan_id", "baslik", "yil", "km", "renk", "fiyat",
           "ilan_tarihi", "il", "ilce", "galeri", "url", "dosya"]


def to_int(text):
    """'19.106' -> 19106, '275.000 TL' -> 275000. Sayı yoksa None."""
    digits = "".join(ch for ch in text if ch.isdigit())
    return int(digits) if digits else None


def parse_row(tr, filename):
    # Her ilan satırında 3 tane aynı sınıflı hücre var: yıl, km, renk (bu sırayla)
    attrs = [td.get_text(strip=True) for td in tr.select("td.searchResultsAttributeValue")]
    location = tr.select_one("td.searchResultsLocationValue").get_text("|", strip=True).split("|")
    title = tr.select_one("a.classifiedTitle")

    return {
        "ilan_id": tr.get("data-id"),
        "baslik": title.get_text(strip=True),
        "yil": to_int(attrs[0]),
        "km": to_int(attrs[1]),
        "renk": attrs[2],
        "fiyat": to_int(tr.select_one("td.searchResultsPriceValue").get_text()),
        "ilan_tarihi": tr.select_one("td.searchResultsDateValue").get_text(" ", strip=True),
        "il": location[0] if location else None,
        "ilce": location[1] if len(location) > 1 else None,
        # Galerilerin ilanlarında mağaza ikonu var, sahibinden ilanlarda yok
        "galeri": int(tr.select_one(".store-icon") is not None),
        "url": title.get("href"),
        "dosya": filename,
    }


def main(folder, out_file):
    rows, seen = [], set()
    for path in sorted(Path(folder).glob("*.html")):
        soup = BeautifulSoup(path.read_text(encoding="utf-8"), "html.parser")
        page_count = 0
        for tr in soup.select("tr.searchResultsItem"):
            if tr.get("data-id") is None:   # reklam satırı, ilan değil
                continue
            row = parse_row(tr, path.name)
            if row["ilan_id"] in seen:      # aynı ilan iki sayfaya düşmüşse atla
                continue
            seen.add(row["ilan_id"])
            rows.append(row)
            page_count += 1
        print(f"{path.name}: {page_count} ilan")

    with open(out_file, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Toplam {len(rows)} ilan -> {out_file}")


if __name__ == "__main__":
    folder = sys.argv[1] if len(sys.argv) > 1 else "sayfalar"
    out = sys.argv[2] if len(sys.argv) > 2 else "cb250r.csv"
    main(folder, out)
