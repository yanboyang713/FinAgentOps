"""Generate the deterministic, illustrative 50-site infrastructure catalog."""
from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Coordinates represent approximate metro centroids; these are not provider
# facility coordinates. Public region names and zone counts are representative.
REGIONS = {
    "Ashburn": (39.0438, -77.4874), "Oregon": (45.5152, -122.6784),
    "Dublin": (53.3498, -6.2603), "Frankfurt": (50.1109, 8.6821),
    "Singapore": (1.3521, 103.8198), "Tokyo": (35.6762, 139.6503),
    "Mumbai": (19.0760, 72.8777), "SaoPaulo": (-23.5505, -46.6333),
    "Amsterdam": (52.3676, 4.9041), "Brussels": (50.8503, 4.3517),
    "London": (51.5072, -0.1276), "Sydney": (-33.8688, 151.2093),
    "Iowa": (41.8780, -93.0977),
}

# Each row is provider, region, metro, zone. The ordered list begins with a
# private/public three-site bridge and then adds providers and geographies in
# a fixed round-robin sequence, so every requested site count is nested.
GROUPS = {
    "private": [
        ("onprem-us-east", "Ashburn", "dc-a"), ("onprem-uk-south", "London", "dc-a"),
        ("onprem-eu-central", "Frankfurt", "dc-a"), ("onprem-ap-southeast", "Singapore", "dc-a"),
        ("onprem-au-east", "Sydney", "dc-a"), ("onprem-us-west", "Oregon", "dc-a"),
        ("onprem-sa-east", "SaoPaulo", "dc-a"), ("onprem-ap-northeast", "Tokyo", "dc-a"),
    ],
    "aws": [
        ("us-east-1", "Ashburn", "a"), ("us-east-1", "Ashburn", "b"), ("us-east-1", "Ashburn", "c"),
        ("us-west-2", "Oregon", "a"), ("us-west-2", "Oregon", "b"), ("us-west-2", "Oregon", "c"),
        ("eu-west-1", "Dublin", "a"), ("eu-west-1", "Dublin", "b"), ("eu-west-1", "Dublin", "c"),
        ("eu-central-1", "Frankfurt", "a"), ("eu-central-1", "Frankfurt", "b"), ("eu-central-1", "Frankfurt", "c"),
        ("ap-southeast-1", "Singapore", "a"), ("ap-southeast-1", "Singapore", "b"),
        ("ap-northeast-1", "Tokyo", "a"), ("ap-northeast-1", "Tokyo", "b"),
        ("ap-south-1", "Mumbai", "a"), ("ap-south-1", "Mumbai", "b"),
        ("sa-east-1", "SaoPaulo", "a"), ("sa-east-1", "SaoPaulo", "b"),
    ],
    "azure": [
        ("eastus", "Ashburn", "1"), ("eastus", "Ashburn", "2"), ("eastus", "Ashburn", "3"),
        ("westus2", "Oregon", "1"), ("westus2", "Oregon", "2"), ("westus2", "Oregon", "3"),
        ("westeurope", "Amsterdam", "1"), ("westeurope", "Amsterdam", "2"), ("westeurope", "Amsterdam", "3"),
        ("northeurope", "Dublin", "1"), ("northeurope", "Dublin", "2"), ("northeurope", "Dublin", "3"),
        ("southeastasia", "Singapore", "1"), ("southeastasia", "Singapore", "2"),
        ("japaneast", "Tokyo", "1"), ("japaneast", "Tokyo", "2"),
        ("australiaeast", "Sydney", "1"), ("australiaeast", "Sydney", "2"),
    ],
    "gcp": [
        ("us-east4", "Ashburn", "a"), ("us-east4", "Ashburn", "b"), ("us-east4", "Ashburn", "c"),
        ("us-west1", "Oregon", "a"), ("us-west1", "Oregon", "b"),
        ("europe-west1", "Brussels", "b"), ("europe-west1", "Brussels", "c"),
        ("europe-west2", "London", "a"), ("europe-west2", "London", "b"),
        ("asia-southeast1", "Singapore", "a"), ("asia-southeast1", "Singapore", "b"),
        ("asia-northeast1", "Tokyo", "a"), ("asia-northeast1", "Tokyo", "b"),
        ("australia-southeast1", "Sydney", "a"), ("australia-southeast1", "Sydney", "b"),
        ("southamerica-east1", "SaoPaulo", "a"), ("southamerica-east1", "SaoPaulo", "b"),
    ],
}

BASE_RATE = {"private": 0.0200, "aws": 0.0209, "azure": 0.0400, "gcp": 0.016752855}
BASE_SPEED = {"private": 0.88, "aws": 1.00, "azure": 0.96, "gcp": 1.04}
EGRESS = {"private": 0.020, "aws": 0.090, "azure": 0.087, "gcp": 0.120}
SPEED_BANDS = (0.78, 0.91, 1.00, 1.13, 1.29)
PRICE_BANDS = (0.84, 0.94, 1.00, 1.12, 1.25)
REGION_PRICE = {"Ashburn": 1.00, "Oregon": 1.00, "Iowa": 0.98,
                "Dublin": 1.05, "Frankfurt": 1.06, "Amsterdam": 1.06,
                "Brussels": 1.05, "London": 1.07, "Singapore": 1.10,
                "Tokyo": 1.12, "Mumbai": 1.06, "Sydney": 1.14,
                "SaoPaulo": 1.18}


def rows():
    ordered = [
        ("private", *GROUPS["private"][0]),
        ("aws", *GROUPS["aws"][0]),
        ("azure", *GROUPS["azure"][0]),
    ]
    positions = {provider: 1 for provider in GROUPS}
    # Interleave providers and locations rather than filling one provider first.
    while len(ordered) < 50:
        advanced = False
        for provider in ("gcp", "aws", "azure", "private"):
            i = positions[provider]
            if i < len(GROUPS[provider]):
                ordered.append((provider, *GROUPS[provider][i]))
                positions[provider] += 1
                advanced = True
                if len(ordered) == 50:
                    break
        if not advanced:
            break
    for i, (provider, region, metro, zone) in enumerate(ordered):
        lat, lon = REGIONS[metro]
        # Rates and speed tiers are scenario values. They deliberately vary
        # independently enough to avoid a single cheapest/fastest provider.
        band = (i * 3 + 1) % len(SPEED_BANDS)
        price_band = (i * 2 + 3) % len(PRICE_BANDS)
        private = provider == "private"
        yield {
            "site_id": f"s{i:02d}", "site_name": f"{provider}-{region}-{zone}",
            "provider": provider, "region": region, "zone": zone, "metro": metro,
            "latitude": lat, "longitude": lon,
            "cpu_factor": round(BASE_SPEED[provider] * SPEED_BANDS[band], 5),
            "hourly_usd": round(BASE_RATE[provider] * REGION_PRICE[metro] * PRICE_BANDS[price_band], 8),
            "availability": 0.997 if private else 0.9995,
            "egress_usd_per_gb": EGRESS[provider],
            "profile_basis": "scenario; provider list-price anchors, regional/site multipliers assumed",
        }


def main():
    target = ROOT / "configs/site_catalog.csv"
    records = list(rows())
    assert len(records) == 50 and len({r["site_id"] for r in records}) == 50
    with target.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)
    print(f"wrote {len(records)} illustrative sites to {target}")


if __name__ == "__main__":
    main()
