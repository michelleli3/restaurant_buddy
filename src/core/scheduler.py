import time
from datetime import time as dtime

import yaml

from src.models import Target
from src.core.notifier import notify
from src import platforms


def load_targets(config_path: str) -> tuple[list[Target], int, int]:
    with open(config_path) as f:
        cfg = yaml.safe_load(f)

    targets = []
    for t in cfg["targets"]:
        targets.append(Target(
            name=t["name"],
            platform=t["platform"],
            venue_id=str(t["venue_id"]),
            party_size=t["party_size"],
            dates=t["dates"],
            earliest_time=dtime.fromisoformat(t["earliest_time"]),
            latest_time=dtime.fromisoformat(t["latest_time"]),
            seat_type=t.get("seat_type"),
        ))

    return targets, cfg.get("poll_interval", 60), cfg.get("max_failures", 10)


def run(config_path: str = "config/search.yaml") -> None:
    targets, poll_interval, max_failures = load_targets(config_path)
    platform_mod = {
        "resy": platforms.resy,
        "opentable": platforms.opentable,
    }

    print(f"Watching {len(targets)} target(s). Polling every {poll_interval}s.")

    while True:
        active = [t for t in targets if not t.booked and t.failures < max_failures]
        if not active:
            print("All targets booked or exhausted. Done.")
            break

        for target in active:
            mod = platform_mod.get(target.platform)
            if mod is None:
                print(f"[{target.name}] unknown platform: {target.platform}")
                continue

            for date in target.dates:
                try:
                    slots = mod.find_slots(target, date)
                except Exception as e:
                    print(f"[{target.name}] error finding slots on {date}: {e}")
                    target.failures += 1
                    continue

                if not slots:
                    print(f"[{target.name}] no slots on {date}")
                    continue

                slot = slots[0]
                print(f"[{target.name}] slot found: {date} {slot.time} ({slot.seat_type}) — booking…")
                try:
                    success = mod.book(target, slot)
                except Exception as e:
                    print(f"[{target.name}] booking error: {e}")
                    target.failures += 1
                    continue

                if success:
                    target.booked = True
                    notify(
                        f"Booked {target.name} for {target.party_size} on {date} at {slot.time} "
                        f"({slot.seat_type or target.platform})"
                    )
                    break

        time.sleep(poll_interval)
