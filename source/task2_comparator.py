from pathlib import Path
import yaml


def load_yaml_files(element_file1, element_file2):
    """
    Task 2 - Function 1

    Load the two YAML files produced by Task 1.

    Args:
        element_file1: Path to the first YAML file.
        element_file2: Path to the second YAML file.

    Returns:
        A tuple containing both KDE dictionaries.
    """

    def load_file(file_path):
        path = Path(file_path)

        if not path.is_file():
            raise FileNotFoundError(
                f"YAML file not found: {path}"
            )

        with path.open("r", encoding="utf-8") as file:
            data = yaml.safe_load(file)

        if not isinstance(data, dict):
            raise ValueError(
                f"Invalid YAML dictionary: {path}"
            )

        for element in data.values():
            if not isinstance(element, dict):
                raise ValueError("Invalid KDE structure.")

            if not isinstance(element.get("name"), str):
                raise ValueError("Invalid KDE name.")

            requirements = element.get("requirements")

            if not isinstance(requirements, list):
                raise ValueError("Invalid KDE requirements.")

            if not all(isinstance(req, str) for req in requirements):
                raise ValueError("Requirements must be strings.")

        return data

    return load_file(element_file1), load_file(element_file2)


def compare_element_names(yaml1, yaml2, output_file):
    """
    Task 2 - Function 2

    Identify differences between KDE names and write
    the results to a text file.

    Args:
        yaml1: First KDE dictionary.
        yaml2: Second KDE dictionary.
        output_file: Destination text file path.

    Returns:
        Path to the generated text file.
    """

    names1 = {
        element["name"].strip()
        for element in yaml1.values()
    }

    names2 = {
        element["name"].strip()
        for element in yaml2.values()
    }

    differences = sorted(
        names1.symmetric_difference(names2)
    )

    if differences:
        result = "\n".join(differences)
    else:
        result = "NO DIFFERENCES IN REGARDS TO ELEMENT NAMES"

    output_path = Path(output_file)

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    output_path.write_text(
        result + "\n",
        encoding="utf-8"
    )

    return output_path


def compare_element_requirements(yaml1, yaml2, output_file):
    """
    Task 2 - Function 3

    Identify differences between KDE requirements and write
    the results to a text file.

    Args:
        yaml1: First KDE dictionary.
        yaml2: Second KDE dictionary.
        output_file: Destination text file path.

    Returns:
        Path to the generated text file.
    """

    def get_requirements(data):
        requirements = set()

        for element in data.values():
            name = element["name"].strip()

            for requirement in element["requirements"]:
                requirements.add(
                    (name, requirement.strip())
                )

        return requirements

    requirements1 = get_requirements(yaml1)
    requirements2 = get_requirements(yaml2)

    differences = sorted(
        requirements1.symmetric_difference(requirements2)
    )

    if differences:
        result = "\n".join(
            f"{name},{requirement}"
            for name, requirement in differences
        )
    else:
        result = (
            "NO DIFFERENCES IN REGARDS TO ELEMENT REQUIREMENTS"
        )

    output_path = Path(output_file)

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    output_path.write_text(
        result + "\n",
        encoding="utf-8"
    )

    return output_path