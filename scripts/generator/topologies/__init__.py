"""Map public topology names to their layout and connectivity modules."""
from . import generic_column, generic_column_nobuffer

TOPOLOGIES = {
    "generic-column": generic_column,
    "generic-column-nobuffer": generic_column_nobuffer,
}
