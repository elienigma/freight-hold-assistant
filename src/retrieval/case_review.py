import json

from collections import defaultdict

from src.retrieval.case_extraction import (
    extract_cases,
    APPROVAL_FILE,
)


def review_cases():

    passages = extract_cases()

    groups = defaultdict(list)

    for item in passages:

        groups[item["text"]].append(item)

    approved = set()

    if APPROVAL_FILE.exists():

        approved = set(json.loads(
            APPROVAL_FILE.read_text(
                encoding="utf-8"
            )
        ))

    print("Total passages:", len(passages))
    print("Unique passages:", len(groups))

    print(
        "Approve only passages without personal "
        "or confidential identifying information."
    )

    print("y = approve, n = reject, q = save and quit")

    def save():

        temporary = APPROVAL_FILE.with_suffix(".tmp")

        temporary.write_text(
            json.dumps(
                sorted(approved),
                indent=2,
            ),
            encoding="utf-8",
        )

        temporary.replace(APPROVAL_FILE)

    for number, (text, items) in enumerate(
        groups.items(), start=1
    ):

        fingerprints = {
            item["fingerprint"]
            for item in items
        }

        if fingerprints.issubset(approved):
            continue

        print("\n" + "=" * 45)

        print(
            f"Unique passage {number}/{len(groups)}"
        )

        print("Occurrences:", len(items))

        print(text)

        while True:

            answer = input(
                "Approve [y/n/q]: "
            ).strip().lower()

            if answer in {"y", "n", "q"}:
                break

        if answer == "q":
            break

        if answer == "y":

            approved.update(fingerprints)

        else:

            approved.difference_update(fingerprints)

        save()

    save()

    valid = {
        item["fingerprint"]
        for item in passages
    }

    print("\nREVIEW SUMMARY")

    print(
        "Approved passages:",
        len(approved & valid),
    )

    print("Total candidates:", len(passages))

    print("Approval fingerprints stored locally.")
    print("Raw passage text persisted: NO")


if __name__ == "__main__":

    review_cases()
