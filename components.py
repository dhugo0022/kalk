import enum
from typing import Union

# types
type number = int | float

class SlotType(enum.Enum):
    # The slot can only hold a variable
    VARIABLE = enum.auto()
    # The slot can only hold an expression
    EXPRESSION = enum.auto()
    # The slot can hold other components
    COMPONENT = enum.auto()

type SlotValue = Union[number, str, 'Component']

class Slot():

    def __init__(self, name: str, type: SlotType, value: SlotValue = None):
        """
            The slot can hold a variable, an expression or a component.\n
            The value of the slot is the value that will be used to generate the SimPy input.\n
            The type of the slot is used to determine what kind of value the slot can hold.\n
        """
        self.name = name
        self.type = type
        self.value = value

    def validate_value(self, sympy_value_identity) -> tuple[bool, str | None]:
        """Validates the value of the slot"""
        if self.type == SlotType.VARIABLE:
            # TODO: Check if the value is a variable
            pass
        elif self.type == SlotType.EXPRESSION:
            # TODO: Check if the value is a valid expression using sympy
            pass
        elif self.type == SlotType.COMPONENT:
            # TODO: Check if the value is a valid component
            pass

class Symbol():

    def __init__(self, name: str, unicode: str, default_size: int):
        self.name = name
        self.unicode = unicode
        self.default_size = default_size

class Component():
    def __init__(
        self,
        parent:  'Component' | None,
        slots: list[Slot],
        # This property will be used to store the symbol that
        # will be used to caracterize the structure
        symbol: Symbol | None = None,
    ):
        self.parent = parent
        self.slots = slots
        self.symbol = Symbol

        if len(self.slots) == 0:
            raise ValueError("The component must have at least one slot")

    def generate_panel(self) -> str:
        """Generates a wx.Panel object that will be used to display the component"""
        pass

    def validate_structure(self) -> tuple[bool, str | None]:
        """Validates the structure of the component"""
        pass
    
    def generate_simpy_identity(self) -> tuple[bool, str | None]:
        """
            Generates the SimPy input equivalent of the component.\n
            If the component is valid, the first element of the tuple will be True\n
            and the second element will be the SimPy input equivalent of the component.\n
            If the component is not valid, the first element of the tuple will be False\n
            and the second element will be an error message.\n
        """
        
        # Checks the structure and, if needed, forwards the structure error.
        valid_structure, error = self.validate_structure()
        if not valid_structure:
            return False, error
            
class Digit(Component):
    def __init__(self, parent: Component | None, value: number):
        super().__init__(
            parent, 
            [
                Slot("digit", SlotType.EXPRESSION, value),
                Slot("exponent", SlotType.COMPONENT)
            ]
        )

    def generate_panel(self) -> str:
        """Generates a wx.Panel object that will be used to display the component"""
        pass