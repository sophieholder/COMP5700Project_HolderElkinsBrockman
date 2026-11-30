import csv
import logging
import tempfile
import time
import zipfile

from pathlib import Path

from source.task3_executor import (
    execute_hadolint_zip,
    export_hadolint_csv
)

CHUNK_SIZE = 10000

output_dir = Path("mock_inputs/full_scan_resumable")
output_dir.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    filename=output_dir / "scan_errors.log",
    level=logging.ERROR,
    filemode="a"
)

rules_file = output_dir / "mapped_rules.txt"

rules_file.write_text(
    "NO DIFFERENCES FOUND\n",
    encoding="utf-8"
)

start_time = time.perf_counter()

with zipfile.ZipFile("dockerfiles.zip") as original:

    files = sorted(
        [
            member
            for member in original.infolist()
            if not member.is_dir()
            and "__MACOSX" not in Path(member.filename).parts
            and not Path(member.filename).name.startswith("._")
            and (
                Path(member.filename).suffix.lower()
                == ".dockerfile"
                or Path(member.filename).name.lower()
                .startswith("dockerfile")
            )
        ],
        key=lambda member: member.filename
    )

    total = len(files)

    print(f"Total Dockerfiles: {total:,}")

    for start in range(0, total, CHUNK_SIZE):

        end = min(start + CHUNK_SIZE, total)

        output_file = (
            output_dir / f"chunk_{start:06d}_{end:06d}.csv"
        )

        if output_file.exists():
            print(
                f"Skipping completed chunk: {start:,}-{end:,}",
                flush=True
            )
            continue

        print(
            f"\nScanning files {start + 1:,}-{end:,}",
            flush=True
        )

        with tempfile.TemporaryDirectory() as temp_dir:

            chunk_zip = Path(temp_dir) / "chunk.zip"

            with zipfile.ZipFile(
                chunk_zip,
                "w",
                compression=zipfile.ZIP_DEFLATED
            ) as chunk:

                for member in files[start:end]:

                    chunk.writestr(
                        member.filename,
                        original.read(member)
                    )

            df = execute_hadolint_zip(
                chunk_zip,
                rules_file
            )

            temporary_output = output_file.with_suffix(".tmp")

            export_hadolint_csv(
                df,
                temporary_output
            )

            temporary_output.replace(output_file)

        print(
            f"Checkpoint saved: {end:,}/{total:,}",
            flush=True
        )

print("\nCombining CSV reports...")

final_csv = output_dir / "hadolint_results.csv"
temporary_csv = final_csv.with_suffix(".tmp")

total_rows = 0
total_violations = 0

with temporary_csv.open(
    "w", newline="", encoding="utf-8"
) as destination:

    writer = csv.writer(destination)

    writer.writerow([
        "FilePath",
        "DefaultSeverity",
        "RULEID",
        "COUNT"
    ])

    for chunk_file in sorted(output_dir.glob("chunk_*.csv")):

        with chunk_file.open(
            newline="", encoding="utf-8"
        ) as source:

            reader = csv.reader(source)

            next(reader)

            for row in reader:

                writer.writerow(row)

                total_rows += 1
                total_violations += int(row[3])

temporary_csv.replace(final_csv)

elapsed = time.perf_counter() - start_time

print("\nFULL DATASET SCAN FINISHED")
print(f"CSV rows: {total_rows:,}")
print(f"Total violations: {total_violations:,}")
print(f"Runtime this session: {elapsed / 60:.2f} minutes")
print(f"Results: {final_csv}")
print(f"Errors: {output_dir / 'scan_errors.log'}")