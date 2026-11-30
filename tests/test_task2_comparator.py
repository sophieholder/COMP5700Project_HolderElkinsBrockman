import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import yaml

from source.task2_comparator import (
    load_yaml_files,
    compare_element_names,
    compare_element_requirements,
)


def test_load_yaml_files(tmp_path):
    """Verify that both KDE YAML files are loaded correctly."""

    sample_data = {
        "element1": {
            "name": "Container User",
            "requirements": [
                "Ensure that a user for the container has been created"
            ]
        }
    }

    file1 = tmp_path / "docker-cis-v0-kdes.yaml"
    file2 = tmp_path / "docker-cis-v1-kdes.yaml"

    file1.write_text(
        yaml.safe_dump(sample_data),
        encoding="utf-8"
    )

    file2.write_text(
        yaml.safe_dump(sample_data),
        encoding="utf-8"
    )

    yaml1, yaml2 = load_yaml_files(file1, file2)

    assert yaml1 == sample_data
    assert yaml2 == sample_data

    from source.task2_comparator import compare_element_names


def test_compare_element_names(tmp_path):
    """Verify that KDE name differences are detected."""

    yaml1 = {
        "element1": {
            "name": "Container User",
            "requirements": ["Use a non-root user"]
        },
        "element2": {
            "name": "Docker Daemon",
            "requirements": ["Enable logging"]
        }
    }

    yaml2 = {
        "element1": {
            "name": "Container User",
            "requirements": ["Use a non-root user"]
        },
        "element2": {
            "name": "Container Runtime",
            "requirements": ["Restrict privileges"]
        }
    }

    output_file = tmp_path / "element_differences.txt"

    result = compare_element_names(
        yaml1, yaml2, output_file
    )

    assert result == output_file

    assert output_file.read_text().splitlines() == [
        "Container Runtime",
        "Docker Daemon"
    ]

    compare_element_names(yaml1, yaml1, output_file)

    assert output_file.read_text().strip() == (
        "NO DIFFERENCES IN REGARDS TO ELEMENT NAMES"
    )

    from source.task2_comparator import compare_element_requirements


def test_compare_element_requirements(tmp_path):
    """Verify that KDE requirement differences are detected."""

    yaml1 = {
        "element1": {
            "name": "Container Images",
            "requirements": [
                "Use a non-root user",
                "Use COPY instead of ADD"
            ]
        }
    }

    yaml2 = {
        "element1": {
            "name": "Container Images",
            "requirements": [
                "Use a non-root user",
                "Add HEALTHCHECK instructions"
            ]
        }
    }

    output_file = tmp_path / "requirement_differences.txt"

    result = compare_element_requirements(
        yaml1, yaml2, output_file
    )

    assert result == output_file

    assert output_file.read_text().splitlines() == [
        "Container Images,Add HEALTHCHECK instructions",
        "Container Images,Use COPY instead of ADD"
    ]

    compare_element_requirements(
        yaml1, yaml1, output_file
    )

    assert output_file.read_text().strip() == (
        "NO DIFFERENCES IN REGARDS TO ELEMENT REQUIREMENTS"
    )
