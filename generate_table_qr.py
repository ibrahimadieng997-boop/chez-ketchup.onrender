import argparse
from pathlib import Path
import qrcode

p=argparse.ArgumentParser(description="Générer les QR Codes des tables Chez Ketchup")
p.add_argument("--base-url", required=True, help="URL HTTPS publique du site")
p.add_argument("--tables", type=int, default=15)
p.add_argument("--output", default="table_qr")
a=p.parse_args(); out=Path(a.output); out.mkdir(exist_ok=True)
for n in range(1,a.tables+1):
    url=f"{a.base_url.rstrip('/')}/?table={n}"
    qrcode.make(url).save(out/f"table-{n:02d}.png")
print(f"{a.tables} QR Codes créés dans {out.resolve()}")
