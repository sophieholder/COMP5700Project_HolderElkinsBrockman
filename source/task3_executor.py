from collections import Counter
from pathlib import Path
import json
import subprocess
import zipfile
import tempfile
import pandas as pd
import logging


def read_comparison_files(element_file, requirement_file):
    """
    Task 3 - Function 1

    Read the two TEXT files produced by Task 2.

    Args:
        element_file: Path to the element-name differences file.
        requirement_file: Path to the requirement differences file.

    Returns:
        A tuple containing the contents of both files.

    Raises:
        FileNotFoundError: If an input file does not exist.
        ValueError: If an input file is empty.
    """

    element_path = Path(element_file)
    requirement_path = Path(requirement_file)

    if not element_path.is_file():
        raise FileNotFoundError(
            f"Element differences file not found: {element_path}"
        )

    if not requirement_path.is_file():
        raise FileNotFoundError(
            f"Requirement differences file not found: {requirement_path}"
        )

    element_text = element_path.read_text(encoding="utf-8").strip()
    requirement_text = requirement_path.read_text(encoding="utf-8").strip()

    if not element_text:
        raise ValueError("Element differences file is empty.")

    if not requirement_text:
        raise ValueError("Requirement differences file is empty.")

    return element_text, requirement_text


import re


# Only map CIS requirements to Hadolint rules when
# there is a clear Dockerfile-level relationship.
CIS_HADOLINT_MAPPINGS = {
    "non-root user": "DL3002",
    "non root user": "DL3002",
    "use a user": "DL3002",
    "user for the container": "DL3002",
    "container user": "DL3002",
    "healthcheck": "DL3057",
    "health check": "DL3057",
    "copy instead of add": "DL3020",
    "copy is used instead of add": "DL3020",
    "secrets are not stored": "DL3064",
    "sensitive data": "DL3064",
    "apt lists": "DL3009",
}


def map_hadolint_rules(element_text, requirement_text, output_file):
    """
    Task 3 - Function 2

    Identify relevant Hadolint rules from CIS Docker differences
    and write the result to a text file.

    Returns:
        A list of mapped rule IDs.
    """

    combined_text = f"{element_text}\n{requirement_text}"
    normalized_text = combined_text.lower()

    no_difference_messages = {
        "no differences found",
        "no differences in regards to element names",
        "no differences in regards to element requirements",
        "no differences in regards to requirements",
        "no differences in regard to element names",
        "no differences in regard to requirements",
    }

    def has_real_difference(text):
        cleaned = text.strip().lower()

        if not cleaned:
            return False

        return cleaned not in no_difference_messages

    differences_exist = (
        has_real_difference(element_text)
        or has_real_difference(requirement_text)
    )

    if not differences_exist:
        result = "NO DIFFERENCES FOUND"
        mapped_rules = []

    else:
        mapped_rules = set()

        for line in normalized_text.splitlines():
            for phrase, rule_id in CIS_HADOLINT_MAPPINGS.items():
                if phrase in line:
                    if rule_id == "DL3002" and "docker daemon" in line:
                        continue

                    mapped_rules.add(rule_id)        

        mapped_rules = sorted(mapped_rules)

        if mapped_rules:
            result = "\n".join(mapped_rules)
        else:
            result = "NO MAPPING FOUND"

    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(result + "\n", encoding="utf-8")

    return mapped_rules



import json
import subprocess
import pandas as pd


REPORT_COLUMNS = [
    "FilePath",
    "DefaultSeverity",
    "RULEID",
    "COUNT",
]

def execute_hadolint_zip(zip_path, rules_file):
    """
    Read the mapped rules file, extract Dockerfiles,
    and execute Hadolint.
    """

    zip_path = Path(zip_path)
    rules_file = Path(rules_file)

    if not zip_path.is_file():
        raise FileNotFoundError(zip_path)

    if not zipfile.is_zipfile(zip_path):
        raise ValueError("Invalid ZIP file.")

    rules_text = rules_file.read_text(
        encoding="utf-8"
    ).strip()

    if rules_text == "NO DIFFERENCES FOUND":
        mapped_rules = None

    elif rules_text == "NO MAPPING FOUND":
        return pd.DataFrame(columns=REPORT_COLUMNS)

    else:
        mapped_rules = rules_text.splitlines()

        if not mapped_rules or not all(
            re.fullmatch(r"(DL|SC)\d{4}", rule)
            for rule in mapped_rules
        ):
            raise ValueError("Invalid mapped rules file.")

    with tempfile.TemporaryDirectory() as temp_dir:
        root = Path(temp_dir).resolve()

        dockerfiles = []

        with zipfile.ZipFile(zip_path, "r") as archive:

            for member in archive.infolist():

                member_path = Path(member.filename)

                if member.is_dir():
                    continue

                if "__MACOSX" in member_path.parts:
                    continue

                if member_path.name.startswith("._"):
                    continue

                if not (
                    member_path.name.lower().startswith("dockerfile")
                    or member_path.suffix.lower() == ".dockerfile"
                ):
                    continue

                destination = (root / member.filename).resolve()

                if not destination.is_relative_to(root):
                    raise ValueError("Unsafe ZIP file path.")

                archive.extract(member, root)

                dockerfiles.append(destination)

        dockerfiles = sorted(dockerfiles)

        if not dockerfiles:
            raise ValueError("No Dockerfiles found in ZIP.")

        df = execute_hadolint(dockerfiles, mapped_rules)

        df["FilePath"] = df["FilePath"].apply(
            lambda path: str(Path(path).relative_to(root))
        )

        return df


def run_hadolint_batch(command, batch):
    """
    Run Hadolint on a batch of Dockerfiles.

    If the batch fails, retry smaller batches
    to isolate problematic Dockerfiles.
    """

    batch_command = command + [
        str(path) for path in batch
    ]

    result = subprocess.run(
        batch_command,
        capture_output=True,
        text=True,
        check=False
    )

    try:
        if result.returncode not in (0, 1):
            raise ValueError(
                f"Exit code: {result.returncode}"
            )

        violations = json.loads(result.stdout)

        if not isinstance(violations, list):
            raise ValueError("Unexpected JSON format")

        return violations

    except (ValueError, json.JSONDecodeError) as exc:

        if len(batch) > 1:
            midpoint = len(batch) // 2

            return (
                run_hadolint_batch(
                    command, batch[:midpoint]
                )
                + run_hadolint_batch(
                    command, batch[midpoint:]
                )
            )

        logging.error(
            "Failed Dockerfile: %s | Error: %s | "
            "Return code: %s | stderr: %s | stdout: %s",
            batch[0],
            exc,
            result.returncode,
            result.stderr[:1000],
            result.stdout[:1000]
        )

        return []    

def execute_hadolint(
    dockerfile_paths,
    mapped_rules=None,
    batch_size=250
):
    """
    Task 3 - Function 3

    Run Hadolint against Dockerfiles in batches
    and return a DataFrame summarizing the findings.
    """

    if batch_size < 1:
        raise ValueError("Batch size must be positive.")

    dockerfile_paths = list(dockerfile_paths)
    selected_rules = set(mapped_rules or [])
    findings = Counter()

    command = ["hadolint", "--format", "json"]

    if not selected_rules or "DL3057" in selected_rules:
        command.extend(["--info", "DL3057"])

    total_files = len(dockerfile_paths)

    for start in range(0, total_files, batch_size):

        batch = dockerfile_paths[start:start + batch_size]

        violations = run_hadolint_batch(
            command,
            batch
        )

        for violation in violations:

            rule_id = violation["code"]

            if selected_rules and rule_id not in selected_rules:
                continue

            key = (
                violation["file"],
                violation["level"],
                rule_id
            )

            findings[key] += 1

        processed = min(start + batch_size, total_files)

        if total_files > batch_size:
            print(
                f"Processed {processed:,}/{total_files:,} Dockerfiles",
                flush=True
            )

    if not findings:
        return pd.DataFrame(columns=REPORT_COLUMNS)

    df = pd.DataFrame(
        (
            (file_path, severity, rule_id, count)
            for (file_path, severity, rule_id)
            , count in findings.items()
        ),
        columns=REPORT_COLUMNS
    )

    return df



def export_hadolint_csv(df, output_file):
    """
    Task 3 - Function 4

    Export Hadolint findings to a CSV file.

    Args:
        df: Pandas DataFrame containing Hadolint findings.
        output_file: Destination CSV file path.

    Returns:
        Path to the generated CSV file.
    """

    if not isinstance(df, pd.DataFrame):
        raise TypeError("Expected a pandas DataFrame.")

    missing_columns = [
        column for column in REPORT_COLUMNS
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    output_path = Path(output_file)

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    df[REPORT_COLUMNS].to_csv(
        output_path,
        index=False
    )

    return output_path
