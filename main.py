import argparse
import logging
import time
import multiprocessing

from pathlib import Path

from source.task1 import (
    validate_input_documents,
    extract_kdes_with_gemma,
    dump_llm_outputs
)

from source.task2_comparator import (
    load_yaml_files,
    compare_element_names,
    compare_element_requirements
)

from source.task3_executor import (
    read_comparison_files,
    map_hadolint_rules,
    execute_hadolint_zip,
    export_hadolint_csv
)


def run_pipeline(doc1, doc2, dockerfiles_zip, output_dir):

    start = time.perf_counter()

    output_dir = Path(output_dir)

    doc1, doc2 = validate_input_documents(doc1, doc2)

    dockerfiles_zip = Path(dockerfiles_zip)

    if not dockerfiles_zip.is_file():
        raise FileNotFoundError(dockerfiles_zip)

    output_dir.mkdir(parents=True, exist_ok=True)

    logging.basicConfig(
        filename=output_dir / "scan_errors.log",
        level=logging.ERROR,
        filemode="w",
        force=True
    )

    # TASK 1: EXTRACTOR

    print("\n=== TASK 1: EXTRACTOR ===", flush=True)

    yaml_file1, yaml_file2, llm_outputs = (
        extract_kdes_with_gemma(
            doc1,
            doc2,
            output_dir
        )
    )

    dump_llm_outputs(
        llm_outputs,
        output_dir / "llm_outputs.txt"
    )

    print("Task 1 completed.", flush=True)

    # TASK 2: COMPARATOR

    print("\n=== TASK 2: COMPARATOR ===", flush=True)

    yaml1, yaml2 = load_yaml_files(
        yaml_file1,
        yaml_file2
    )

    element_file = compare_element_names(
        yaml1,
        yaml2,
        output_dir / "element_differences.txt"
    )

    requirement_file = compare_element_requirements(
        yaml1,
        yaml2,
        output_dir / "requirement_differences.txt"
    )

    print("Task 2 completed.", flush=True)

    # TASK 3: EXECUTOR

    print("\n=== TASK 3: EXECUTOR ===", flush=True)

    elements, requirements = read_comparison_files(
        element_file,
        requirement_file
    )

    rules_file = output_dir / "mapped_rules.txt"

    rules = map_hadolint_rules(
        elements,
        requirements,
        rules_file
    )

    print("Mapped rules:", rules, flush=True)

    df = execute_hadolint_zip(
        dockerfiles_zip,
        rules_file
    )

    csv_file = export_hadolint_csv(
        df,
        output_dir / "hadolint_results.csv"
    )

    print("Task 3 completed.", flush=True)

    # FINAL SUMMARY

    elapsed = time.perf_counter() - start

    print("\n=== PIPELINE COMPLETE ===")
    print(f"Output directory: {output_dir}")
    print(f"CSV file: {csv_file}")
    print(f"CSV rows: {len(df):,}")
    print(f"Total violations: {df['COUNT'].sum():,}")
    print(f"Runtime: {elapsed / 60:.2f} minutes")
    print("Review scan_errors.log for failed analyses.")

    return csv_file


def main():

    parser = argparse.ArgumentParser(
        description=(
            "CIS Docker Benchmark Requirement Analyzer"
        )
    )

    parser.add_argument(
        "doc1",
        help="Path to first CIS Docker Benchmark PDF"
    )

    parser.add_argument(
        "doc2",
        help="Path to second CIS Docker Benchmark PDF"
    )

    parser.add_argument(
        "dockerfiles",
        help="Path to Dockerfiles ZIP"
    )

    parser.add_argument(
        "--output-dir",
        default="outputs",
        help="Directory for generated results"
    )

    args = parser.parse_args()

    run_pipeline(
        args.doc1,
        args.doc2,
        args.dockerfiles,
        args.output_dir
    )


if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()