"""Deterministic fake data for Distribuidora Meridiano (a fictional company)."""

import random
from dataclasses import dataclass
from datetime import date, timedelta

from faker import Faker

MONTHS_ES = [
    "enero",
    "febrero",
    "marzo",
    "abril",
    "mayo",
    "junio",
    "julio",
    "agosto",
    "septiembre",
    "octubre",
    "noviembre",
    "diciembre",
]

# Marcas inventadas para el catálogo.
BRANDS = ("Kaltor", "Ondara", "Vesmet", "Brunnel", "Tecsur", "Mirandi")


@dataclass(frozen=True)
class Company:
    name: str
    cuit: str
    address: str
    city: str
    representative: str
    role: str


@dataclass(frozen=True)
class Product:
    code: str
    category: str
    description: str
    unit: str
    list_price: float
    discounts: tuple[float, float, float]  # 1-9, 10-49, 50+ unidades


def fake_cuit(rng: random.Random, prefix: int = 30) -> str:
    """Synthetic CUIT with a valid check digit (needed later for PII detection tests)."""
    while True:
        body = f"{prefix}{rng.randint(50_000_000, 79_999_999)}"
        weights = (5, 4, 3, 2, 7, 6, 5, 4, 3, 2)
        remainder = 11 - sum(int(d) * w for d, w in zip(body, weights, strict=True)) % 11
        if remainder == 10:
            continue
        check = 0 if remainder == 11 else remainder
        return f"{body[:2]}-{body[2:]}-{check}"


def meridiano(rng: random.Random) -> Company:
    return Company(
        name="Distribuidora Meridiano S.A.",
        cuit=fake_cuit(rng),
        address="Av. de los Constituyentes 4180",
        city="Rosario, Santa Fe",
        representative="Laura Inés Ferraro",
        role="Apoderada",
    )


def counterparty(fake: Faker, rng: random.Random) -> Company:
    suffix = rng.choice(("S.A.", "S.R.L.", "S.A.S."))
    return Company(
        name=f"{fake.last_name()} {rng.choice(('y Asociados', 'Hnos.', 'Industrial', 'Metalúrgica', 'Construcciones'))} {suffix}",  # noqa: E501
        cuit=fake_cuit(rng),
        address=fake.street_address(),
        city=f"{fake.city()}, {fake.province()}",
        representative=fake.name(),
        role=rng.choice(("Presidente", "Socio gerente", "Apoderado", "Director comercial")),
    )


def date_es(d: date) -> str:
    return f"{d.day} de {MONTHS_ES[d.month - 1]} de {d.year}"


def money(value: float) -> str:
    """Argentine format: $ 12.345,67"""
    integer, decimals = f"{value:,.2f}".split(".")
    return f"$ {integer.replace(',', '.')},{decimals}"


def pct(value: float) -> str:
    return f"{value:.1f} %".replace(".", ",")


def random_date(rng: random.Random, start: date, days: int) -> date:
    return start + timedelta(days=rng.randint(0, days))


# Catálogo por lista: categoría -> (descripciones base, variantes, unidad, rango de precio)
CATALOGS: dict[str, dict[str, tuple[tuple[str, ...], tuple[str, ...], str, tuple[int, int]]]] = {
    "Herramientas eléctricas y manuales": {
        "Taladros y atornilladores": (
            ("Taladro percutor", "Atornillador inalámbrico", "Rotomartillo SDS Plus"),
            ("13 mm 750 W", "18 V 2 Ah", "20 V 4 Ah", "800 W con maletín"),
            "unidad",
            (60_000, 420_000),
        ),
        "Amoladoras y sierras": (
            ("Amoladora angular", "Sierra circular", "Sierra caladora"),
            ("115 mm 850 W", "180 mm 2000 W", "185 mm 1400 W", "650 W velocidad variable"),
            "unidad",
            (55_000, 380_000),
        ),
        "Herramientas manuales": (
            (
                "Llave combinada",
                "Juego de destornilladores",
                "Pinza universal",
                "Martillo carpintero",
            ),
            ("8 mm", "13 mm", "6 piezas", "200 mm", "27 mm mango fibra"),
            "unidad",
            (4_000, 45_000),
        ),
        "Medición": (
            ("Cinta métrica", "Nivel de burbuja", "Calibre digital"),
            ("5 m", "8 m", "60 cm aluminio", "150 mm"),
            "unidad",
            (6_000, 90_000),
        ),
    },
    "Fijaciones y tornillería": {
        "Tornillos": (
            ("Tornillo autoperforante", "Tornillo para madera", "Tornillo hexagonal galvanizado"),
            ("8 x 1/2", "10 x 3/4", "6 x 40 mm", "M8 x 50", "M10 x 70"),
            "caja x 100",
            (3_500, 38_000),
        ),
        "Bulones y tuercas": (
            ("Bulón cabeza hexagonal", "Tuerca hexagonal", "Arandela plana"),
            ("M6", "M8", "M10", "M12", '1/2"'),
            "caja x 50",
            (2_500, 30_000),
        ),
        "Anclajes": (
            ("Taco nylon", "Anclaje químico", "Anclaje expansivo"),
            ("6 mm", "8 mm", "10 mm", "3/8 x 3"),
            "caja x 100",
            (3_000, 52_000),
        ),
        "Remaches": (
            ("Remache pop aluminio", "Remache pop acero"),
            ("3,2 x 8", "4 x 10", "4,8 x 12"),
            "caja x 500",
            (6_000, 28_000),
        ),
    },
    "Seguridad industrial (EPP)": {
        "Protección de manos": (
            ("Guante de vaqueta", "Guante nitrilo", "Guante anticorte nivel 5"),
            ("talle 8", "talle 9", "talle 10"),
            "par",
            (2_200, 18_000),
        ),
        "Protección ocular y respiratoria": (
            ("Anteojo de seguridad", "Máscara semifacial", "Barbijo N95"),
            ("claro antiempañante", "oscuro", "doble filtro", "caja x 20"),
            "unidad",
            (1_800, 65_000),
        ),
        "Calzado": (
            ("Botín de seguridad puntera de acero", "Bota de PVC"),
            ("talle 40", "talle 42", "talle 44"),
            "par",
            (28_000, 95_000),
        ),
        "Altura": (
            ("Arnés de seguridad", "Cabo de vida doble", "Casco dieléctrico"),
            ("4 argollas", "con absorbedor", "clase E", "con barbijo"),
            "unidad",
            (14_000, 160_000),
        ),
    },
}


def build_catalog(rng: random.Random, title: str, prefix: str) -> list[Product]:
    products: list[Product] = []
    for category, (bases, variants, unit, (low, high)) in CATALOGS[title].items():
        for base in bases:
            for variant in rng.sample(variants, k=min(len(variants), rng.randint(3, 5))):
                d1 = rng.choice((0.0, 0.0, 2.0, 3.0))
                d2 = d1 + rng.choice((3.0, 4.0, 5.0))
                d3 = d2 + rng.choice((3.0, 5.0, 7.0))
                products.append(
                    Product(
                        code=f"{prefix}-{len(products) + 1:04d}",
                        category=category,
                        description=f"{base} {variant} {rng.choice(BRANDS)}",
                        unit=unit,
                        list_price=round(rng.uniform(low, high), -1),
                        discounts=(d1, d2, d3),
                    )
                )
    return products
