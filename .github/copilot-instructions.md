# Workflow

The environment variable `DEPS_IMAGE` contains the Docker image with all dependencies pre-installed.
**All project code and tests MUST run inside this container:**

```bash
docker run --rm -v "$(pwd):/repo" -w /repo "$DEPS_IMAGE" python3 -m pytest tests/test_cookiecutter_local_no_input.py::test_cookiecutter_dict_values_in_context tests/test_default_extensions.py::test_jinja2_time_extension tests/test_generate_files.py::test_generate_files tests/test_generate_files.py::test_generate_files_with_overwrite_if_exists tests/test_output_folder.py::test_output_folder -xvs
```

Do NOT `pip install` on the host — the container already has everything.
Make sure all tests passed after making changes.
