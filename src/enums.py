from enum import Enum

class Permission(Enum):
    View = 1
    Create = 2
    Edit = 4
    Delete = 8