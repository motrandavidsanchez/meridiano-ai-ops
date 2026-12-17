"""Render the synthetic corpus to PDF and write a manifest.

Usage: python -m meridiano_synthetic --out /out [--seed 42]
"""

import argparse
import hashlib
import json
import random
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

from faker import Faker
from jinja2 import Environment, PackageLoader, StrictUndefined, select_autoescape
from weasyprint import HTML

from meridiano_synthetic import fakes

# Fecha de referencia fija: el corpus no depende del día en que se genera.
BASE_DATE = date(2026, 1, 5)


@dataclass(frozen=True)
class DocSpec:
    doc_id: str
    area: str
    doc_type: str
    title: str
    template: str
    context: dict[str, Any]


def contract_specs(fake: Faker, rng: random.Random) -> list[DocSpec]:
    us = fakes.meridiano(rng)
    specs: list[DocSpec] = []
    kinds = ("cliente", "cliente", "cliente", "proveedor", "proveedor")
    for n, kind in enumerate(kinds, start=1):
        other = fakes.counterparty(fake, rng)
        signed = fakes.random_date(rng, BASE_DATE.replace(year=2025), 300)
        lines = rng.sample(
            [
                "Herramientas eléctricas",
                "Herramientas manuales",
                "Fijaciones y tornillería",
                "Seguridad industrial (EPP)",
                "Medición",
                "Abrasivos",
            ],
            k=4,
        )
        specs.append(
            DocSpec(
                doc_id=f"FIN-CM-{n:03d}",
                area="finance",
                doc_type="framework_contract",
                title=f"Contrato marco de {'suministro' if kind == 'cliente' else 'provisión'}"
                f" con {other.name}",
                template="contrato_marco.html.j2",
                context={
                    "kind": kind,
                    "number": f"CM-{signed.year}-{rng.randint(100, 999)}",
                    "meridiano": us,
                    "other": other,
                    "signed": signed,
                    "term_months": rng.choice((12, 24, 36)),
                    "payment_days": rng.choice((30, 45, 60)),
                    "early_payment_discount": rng.choice((1.5, 2.0, 3.0)),
                    "early_payment_days": 10,
                    "credit_limit": rng.choice((15, 25, 40, 60, 90)) * 1_000_000,
                    "late_interest": rng.choice((3.0, 4.0, 5.0)),
                    "price_update_days": rng.choice((30, 60, 90)),
                    "delivery_hours": rng.choice((48, 72, 96)),
                    "notice_days": rng.choice((30, 60, 90)),
                    "jurisdiction": rng.choice(
                        ("Rosario", "Ciudad Autónoma de Buenos Aires", "Córdoba")
                    ),
                    "conditions": [
                        {
                            "line": line,
                            "discount": rng.choice((3.0, 5.0, 7.5, 10.0)),
                            "min_order": rng.choice((150_000, 300_000, 500_000)),
                            "lead_days": rng.choice((2, 3, 5, 7)),
                        }
                        for line in lines
                    ],
                },
            )
        )
    return specs


def price_list_specs(rng: random.Random) -> list[DocSpec]:
    specs: list[DocSpec] = []
    for n, (title, prefix) in enumerate(
        [
            ("Herramientas eléctricas y manuales", "HER"),
            ("Fijaciones y tornillería", "FIJ"),
            ("Seguridad industrial (EPP)", "EPP"),
        ],
        start=1,
    ):
        products = fakes.build_catalog(rng, title, prefix)
        by_category: dict[str, list[fakes.Product]] = {}
        for product in products:
            by_category.setdefault(product.category, []).append(product)
        specs.append(
            DocSpec(
                doc_id=f"COM-LP-{n:03d}",
                area="sales",
                doc_type="price_list",
                title=f"Lista de precios: {title}",
                template="lista_precios.html.j2",
                context={
                    "list_name": title,
                    "number": f"LP-{prefix}-2026-01",
                    "valid_from": BASE_DATE,
                    "by_category": by_category,
                    "freight_threshold": rng.choice((250_000, 400_000)),
                },
            )
        )
    return specs


def manual_specs(rng: random.Random) -> list[DocSpec]:
    common = {"meridiano": fakes.meridiano(rng), "effective": BASE_DATE}
    return [
        DocSpec(
            doc_id="SOP-MAN-001",
            area="support",
            doc_type="policy",
            title="Política de devoluciones",
            template="manual_devoluciones.html.j2",
            context={**common, "version": "3.2", "restocking_fee": rng.choice((10, 15, 20))},
        ),
        DocSpec(
            doc_id="SOP-MAN-002",
            area="support",
            doc_type="policy",
            title="Política de garantías",
            template="manual_garantias.html.j2",
            context={**common, "version": "2.0", "brands": fakes.BRANDS},
        ),
        DocSpec(
            doc_id="OPS-MAN-001",
            area="operations",
            doc_type="procedure",
            title="Procedimiento de despacho y remitos",
            template="manual_despacho.html.j2",
            context={**common, "version": "1.4", "cutoff_hour": rng.choice((13, 14, 15))},
        ),
    ]


def build_env() -> Environment:
    env = Environment(
        loader=PackageLoader("meridiano_synthetic", "templates"),
        autoescape=select_autoescape(["html", "j2"]),
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    env.filters["money"] = fakes.money
    env.filters["pct"] = fakes.pct
    env.filters["date_es"] = fakes.date_es
    return env


def generate(out_dir: Path, seed: int) -> list[dict[str, Any]]:
    fake = Faker("es_AR")
    fake.seed_instance(seed)
    rng = random.Random(seed)
    env = build_env()
    templates_dir = Path(__file__).parent / "templates"

    specs = contract_specs(fake, rng) + price_list_specs(rng) + manual_specs(rng)
    pdf_dir = out_dir / "pdf"
    pdf_dir.mkdir(parents=True, exist_ok=True)

    manifest: list[dict[str, Any]] = []
    for spec in specs:
        html = env.get_template(spec.template).render(
            doc_id=spec.doc_id, title=spec.title, **spec.context
        )
        document = HTML(string=html, base_url=str(templates_dir)).render()
        path = pdf_dir / f"{spec.doc_id}.pdf"
        document.write_pdf(path)
        manifest.append(
            {
                "doc_id": spec.doc_id,
                "area": spec.area,
                "doc_type": spec.doc_type,
                "title": spec.title,
                "file": f"pdf/{path.name}",
                "pages": len(document.pages),
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            }
        )
        print(f"{spec.doc_id}  {spec.area:<10}  {len(document.pages):>2} pages  {spec.title}")

    (out_dir / "manifest.json").write_text(
        json.dumps({"seed": seed, "documents": manifest}, ensure_ascii=False, indent=2) + "\n"
    )
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    generate(args.out, args.seed)
