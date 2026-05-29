from tools.files import get_file_tree, list_files, read_file
from tools.search import search_code
from tools.tests import run_tests


TOOL_REGISTRY = {
    "list_files": list_files,
    "search_code": search_code,
    "read_file": read_file,
    "get_file_tree": get_file_tree,
    "run_tests": run_tests,
}

