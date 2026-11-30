import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import yaml

from source import task1


def test_extract_kdes_with_gemma(tmp_path, monkeypatch):
    """Verify that Gemma extraction generates both YAML files."""

    doc1 = tmp_path / "docker-cis-v0.pdf"
    doc2 = tmp_path / "docker-cis-v1.pdf"

    sample_output = """
element1:
  name: Container User
  requirements:
    - Ensure that a user for the container has been created
"""

    monkeypatch.setattr(
        task1,
        "validate_input_documents",
        lambda a, b: (doc1, doc2)
    )

    monkeypatch.setattr(
        task1,
        "_summary_table_lines",
        lambda text: [
            "4 Container Images and Build File Configuration",
            "4.1 Ensure that a user for the container has been created (Manual)"
        ]
    )

    monkeypatch.setattr(
        task1,
        "extract_pdf_text",
        lambda path: "Ensure that a user for the container has been created"
    )

    monkeypatch.setattr(
        task1,
        "_load_gemma_model",
        lambda: None
    )

    monkeypatch.setattr(
        task1,
        "_run_gemma_prompt",
        lambda generator, prompt: sample_output
    )

    yaml1, yaml2, llm_outputs = task1.extract_kdes_with_gemma(
        doc1,
        doc2,
        tmp_path
    )

    assert yaml1.exists()
    assert yaml2.exists()

    assert yaml1.name == "docker-cis-v0-kdes.yaml"
    assert yaml2.name == "docker-cis-v1-kdes.yaml"

    expected = yaml.safe_load(sample_output)

    assert yaml.safe_load(yaml1.read_text()) == expected
    assert yaml.safe_load(yaml2.read_text()) == expected

    assert len(llm_outputs) == 6

    assert {record["prompt_type"] for record in llm_outputs} == {
        "Zero-Shot",
        "Few-Shot",
        "Chain-of-Thought"
    }


def test_dump_llm_outputs(tmp_path):
    """Verify that LLM outputs are written in the required format."""

    llm_outputs = [
        {
            "llm_name": "google/gemma-3-1b-it",
            "prompt_used": "Identify the key data elements.",
            "prompt_type": "Zero-Shot",
            "llm_output": "element1:\n  name: Container User"
        }
    ]

    output_file = tmp_path / "llm_outputs.txt"

    result = task1.dump_llm_outputs(
        llm_outputs,
        output_file
    )

    assert result == output_file
    assert result.exists()

    content = result.read_text(encoding="utf-8")

    assert "*LLM Name*" in content
    assert "*Prompt Used*" in content
    assert "*Prompt Type*" in content
    assert "*LLM Output*" in content

    assert "google/gemma-3-1b-it" in content
    assert "Identify the key data elements." in content
    assert "Zero-Shot" in content
    assert "Container User" in content