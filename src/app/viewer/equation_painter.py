import enum
from typing import Dict, ClassVar
from abc import ABC, ABCMeta, abstractmethod
from typing import Self, cast
from immutabledict import immutabledict

from shiboken6.Shiboken import Object

from PySide6.QtWidgets import (
    QGraphicsScene, QGraphicsWidget, QGraphicsView, QGraphicsRectItem, QGraphicsTextItem, QGraphicsLinearLayout , QGraphicsGridLayout, QSizePolicy, QGraphicsSceneMouseEvent, QGraphicsAnchorLayout, QGraphicsLayout
)
from PySide6.QtGui import (
    QKeySequence, QGuiApplication, QPainter, QBrush, QPen, QKeyEvent, QFontMetricsF
)
from PySide6.QtCore import Qt, QEvent, QRectF, QSizeF, QMarginsF, QTimer

from resources import DefaultFontFamily

# CONSTANTS

BACKGROUND_Z_INDEX = -1

MATH_TEXT_DEFAULT_FONT_SIZE = 12
MATH_TEXT_SCRIPT_FONT_SIZE = 10
MATH_TEXT_BIG_OPERATOR_FONT_SIZE = 20

QT_NUMBER_KEYS = [Qt.Key.Key_0, Qt.Key.Key_1, Qt.Key.Key_2, Qt.Key.Key_3, Qt.Key.Key_4, Qt.Key.Key_5, Qt.Key.Key_6, Qt.Key.Key_7, Qt.Key.Key_8, Qt.Key.Key_9]
QT_LETTER_KEYS = [Qt.Key.Key_A, Qt.Key.Key_B, Qt.Key.Key_C, Qt.Key.Key_D, Qt.Key.Key_E, Qt.Key.Key_F, Qt.Key.Key_G, Qt.Key.Key_H, Qt.Key.Key_I, Qt.Key.Key_J, Qt.Key.Key_K, Qt.Key.Key_L, Qt.Key.Key_M, Qt.Key.Key_N, Qt.Key.Key_O, Qt.Key.Key_P, Qt.Key.Key_Q, Qt.Key.Key_R, Qt.Key.Key_S, Qt.Key.Key_T, Qt.Key.Key_U, Qt.Key.Key_V, Qt.Key.Key_W, Qt.Key.Key_X, Qt.Key.Key_Y, Qt.Key.Key_Z]
QT_PUNCTUATIONS_KEYS = [Qt.Key.Key_Period, Qt.Key.Key_Comma]
QT_BASIC_ARITHMETIC_KEYS = [Qt.Key.Key_Plus, Qt.Key.Key_Minus, Qt.Key.Key_Asterisk]

DEFAULT_ARITHMETIC_OPERATOR_MARGINS = QMarginsF(2, 0, 2, 0)
DEFAULT_SUMMATION_OPERATOR_MARGINS = QMarginsF(3, 0, 3, 0)

DEFAULT_CARET_WIDTH = 2
DEFAULT_CARET_MARGINS = QMarginsF(0, 0, 0.5, 0)
# We'll only process clicks 60% to the left of the center and the rest to the right (mimicking MathJax, sort of...)
DEFAULT_CARET_LEFT_FOCUS_PERCENTAGE = 60

class Expression(enum.Enum):
    # Core
    DECIMAL_SEPARATOR = enum.auto()
    VARIABLE = enum.auto()
    NUMBER = enum.auto()

    # Basic Arithmetic
    ADDITION = enum.auto()
    SUBTRACTION = enum.auto()
    MULTIPLICATION = enum.auto()
    DIVISION = enum.auto()

    # Core Operations
    FRACTION = enum.auto()
    SQUARE_ROOT = enum.auto()
    ROOT = enum.auto()
    LOGARITHM = enum.auto()

    # Operators
    SUMMATION = enum.auto()
    PRODUCT = enum.auto()
    INTEGRAL = enum.auto()
    DERIVATIVE = enum.auto()

class ExpressionTrigger():
    """
    Trigger used to spawn the expression inside an ExpressionContainer instance.
    Even though the key parameter can accept multiple values, only one will be
    checked at a time, even with the modifiers.
    """
    def __init__(self, keys: list[Qt.Key], modifiers: Qt.KeyboardModifier | None):
        self.keys = keys
        self.modifiers = modifiers

class QABCMeta(ABCMeta, type(QGraphicsWidget)):
    """
    Class used to bridge the gap and avoid conflict between Shiboken's metadata 
    generation and Python's when using abstract.
    
    It also ensures that the abstract "setup_expression" function is only executed 
    at the end of the __init__ chain. So the version of this function that gets executed
    is the childs.
    """
    def __call__(cls, *args, **kwargs):
        # Runs __new__ and the full __init__ chain (Parent -> Child)
        instance = super().__call__(*args, **kwargs)
        
        # Runs only after the child's __init__ is completely finished
        if hasattr(instance, "setup_expression"):
            instance.setup_expression()
            
        return instance

class ExpressionUnit(QGraphicsWidget, ABC, metaclass=QABCMeta):
    def __init__(
        self,
        parent = None
    ):
        super().__init__(parent)

    @abstractmethod
    def setup_expression(self):
        """
        This function will only be executed once in the class initiation
        """
        pass

    @abstractmethod
    def generate_math_output(self) -> str:
        pass

class ExpressionRegistry:
    _registry: ClassVar[Dict[Expression, type[ExpressionUnit]]] = {}

    @classmethod
    def register(cls, expression: Expression, expression_class: type[ExpressionUnit]):
        if expression in cls._registry.keys():
            raise ValueError(f"There's already an expression class registered: {expression}.")
        
        cls._registry[expression] = expression_class

    @classmethod
    def instantiate(cls, key: Expression, parent = None) -> ExpressionUnit:
        expression_class = cls._registry.get(key)

        if expression_class is None:
            raise ValueError(f"You're trying to instantiate an expression unit that isn't registered: {key}.")

        return expression_class(parent)

def register_expression(*expressions: Expression):
    def decorator(expression_class: type[ExpressionUnit]):
        for expression in expressions:
            ExpressionRegistry.register(expression, expression_class)
        return expression_class

    return decorator

class SpacedExpressionUnit(ExpressionUnit, ABC):
    def __init__(
        self,
        margins: QMarginsF = QMarginsF(0, 0, 0, 0),
        parent = None
    ):
        super().__init__(parent=parent)
        self.margins = margins
      
    def setup_expression(self):
        self.wrapper_layout = QGraphicsLinearLayout(parent=self)
        self.wrapper_layout.setSpacing(0)
        self.wrapper_layout.setContentsMargins(self.margins.left(), self.margins.top(), self.margins.right(), self.margins.bottom())

        self.wrapper_layout.addItem(self.create_contained_expression(parent_widget = self))
        
        self.setLayout(self.wrapper_layout)

    def sizeHint(self, which, constraint=QSizeF()):
        if which == Qt.SizeHint.PreferredSize:
            return self.wrapper_layout.preferredSize()
        elif which == Qt.SizeHint.MinimumSize:
            return self.wrapper_layout.minimumSize()
        elif which == Qt.SizeHint.MaximumSize:
            return self.wrapper_layout.maximumSize()
        return super().sizeHint(which, constraint)
        
    @abstractmethod
    def create_contained_expression(self, parent_widget: QGraphicsWidget) -> QGraphicsWidget:
        pass

class StaticExpressionUnit(SpacedExpressionUnit):
    def __init__(
        self, 
        symbol: str,
        font_family: DefaultFontFamily,
        font_size: int,
        margins: QMarginsF = QMarginsF(0, 0, 0, 0),
        parent=None
    ):
        self.symbol = symbol
        self.font_family = font_family
        self.font_size = font_size
        super().__init__(margins=margins, parent=parent)
    
    def create_contained_expression(self, parent_widget) -> QGraphicsWidget:
        self._container = QGraphicsWidget(parent=parent_widget)
        
        """
        Since Python's garbage collector and Qt's C++ parent-child memory model manage object lifetimes
        independently, C++ objects might be deleted while Python still holds a wrapper or vice-versa.
        To avoid that in our context, we'll hold the references ourselves with python.
        """
        self.center_text = QGraphicsTextItem(self.symbol, parent=self._container)
        self.center_text.setFont(self.font_family.create_font(self.font_size))
        self.center_text.setDefaultTextColor(Qt.GlobalColor.black) # TODO: change color by configuration

        """
        Removes the baseline present in the QTextDocument that QGraphicsTextItems uses
        This is used to remove the space between texts 
        """
        self.center_text.document().setDocumentMargin(0)

        # Makes it so that the QGraphicsWidget container wraps around the text
        text_rect = self.center_text.boundingRect()
        self._container.setMinimumSize(text_rect.width(), text_rect.height())
        self._container.setPreferredSize(text_rect.width(), text_rect.height())
        self._container.setMaximumSize(text_rect.width(), text_rect.height())
        
        self._container.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        return self._container

    # TODO: symbol based math output
    def generate_math_output(self) -> str:
        return ""
        
class GroupSlotType(enum.Enum):
    INPUT = enum.auto()
    STRUCTURE = enum.auto()

class GroupSlotNature(enum.Enum):
    ALWAYS_ACTIVE = enum.auto()
    CAN_BE_HIDDEN = enum.auto()

class ExpressionGroupSlot():
    def __init__(
        self,
        name: str,
        type: GroupSlotType,
        nature: GroupSlotNature = GroupSlotNature.ALWAYS_ACTIVE,
        # Used only for structure slots
        symbol: str | None = None,
        font_family: DefaultFontFamily = DefaultFontFamily.NEWCM10_MATH,
        font_size: int = MATH_TEXT_DEFAULT_FONT_SIZE,
    ):
        self.name = name
        self.type = type
        self.nature = nature
        self.symbol = symbol
        self.font_family = font_family
        self.font_size = font_size

class ExpressionGroup[T: ExpressionGroupSlot](SpacedExpressionUnit, ABC):
    def __init__(self, 
        slots: tuple[T, ...],
        margins: QMarginsF = QMarginsF(0, 0, 0, 0),
        parent = None
    ):
        super().__init__(margins=margins, parent=parent)
        # Wraps in slots to remove duplicates
        self.slots = set(slots)
        self.slot_map = immutabledict({slot.name: slot for slot in self.slots})
        self._slot_visible_map: Dict[T, bool] = {}

    @abstractmethod
    def remove_group_item(self, slot: T):
        pass

    @abstractmethod
    def add_group_item(self, slot: T):
        pass

    def create_slot_item(self, slot: T, parent = None) -> QGraphicsWidget:
        expression_item: QGraphicsWidget
        
        if slot.type  == GroupSlotType.INPUT:
            expression_item = ExpressionContainer(False, font_family=slot.font_family, font_size=slot.font_size, parent=parent)
        else:
            if slot.symbol is None:
                raise ValueError(f"The slot symbol for a structure group slot ({slot.name}) must be defined.")
            
            if slot.font_family is None:
                raise ValueError(f"The slot font family for a structure group slot ({slot.name}) must be defined.")
            
            if slot.font_size < 1:
                raise ValueError(f"The slot font size for a structure group slot ({slot.name}) must be higher than 0.")

            expression_item = StaticExpressionUnit(slot.symbol, slot.font_family, slot.font_size, parent=parent)

        return expression_item

    def slot(self, name: str) -> T | None:
        return self.slot_map.get(name)
    
    def is_slot_visible(self, slot: T) -> bool:
        if slot is None:
            raise ValueError(f"This expression doesn't have the slot whose visibility you're trying to check: {slot}.")
        
        slot_visible = self._slot_visible_map.get(slot)
        if slot_visible is None:
            raise ValueError(f"The visiblity of the slot: {slot}. Must not be None.")
        
        return slot_visible

    def spawn_slot(self, name: str):
        slot = self.slot_map.get(name)
    
        if slot is None:
            raise ValueError(f"This expression doesn't have the slot you trying to destroy: {slot}.")
        
        if self.is_slot_visible(slot):
            return
        
        self.add_group_item(slot)
        self.updateGeometry()

        self._slot_visible_map[slot] = True

    def destroy_slot(self, name: str):
        slot = self.slot_map.get(name)

        if slot is None:
            raise ValueError(f"This expression doesn't have the slot you trying to destroy: {slot}.")
        
        if slot.nature == GroupSlotNature.ALWAYS_ACTIVE:
            raise ValueError(f"You shouldn't be trying to destroy an always active slot: {slot}.")
        
        if not self.is_slot_visible(slot):
            return

        self.remove_group_item(slot)
        self.updateGeometry()

class ExpressionGridSlot(ExpressionGroupSlot):
    
    def __init__(
        self,
        name: str,
        row: int,
        column: int,
        type: GroupSlotType,
        nature: GroupSlotNature = GroupSlotNature.ALWAYS_ACTIVE,
        spawn_visible: bool = True,
        alignment: Qt.AlignmentFlag =Qt.AlignmentFlag.AlignCenter,
        # Used only for structure slots
        symbol: str | None = None,
        font_family: DefaultFontFamily = DefaultFontFamily.NEWCM10_MATH,
        font_size: int = MATH_TEXT_DEFAULT_FONT_SIZE,
    ):
        super().__init__(name, type, nature, symbol, font_family, font_size)
        self.row = row
        self.column = column
        self.spawn_visible = spawn_visible
        self.alignment = alignment

class ExpressionGrid(ExpressionGroup[ExpressionGridSlot]):
    """
    Creates a grid to hold multiple expressions in a structured manner.

    If the slot type is a structure, then a StaticExpressionUnit will be
    used to represent it, otherwise a ExpressionContainer will be used.
    """
    def __init__(self, 
        slots: tuple[ExpressionGridSlot, ...],
        margins: QMarginsF = QMarginsF(0, 0, 0, 0),
        parent = None
    ):
        super().__init__(slots, margins=margins, parent=parent)

    def create_contained_expression(self, parent_widget: QGraphicsWidget) -> QGraphicsWidget:
        self._container = QGraphicsWidget(parent=parent_widget)
        
        # Setting up grid 
        self._grid = QGraphicsGridLayout(self._container)
        self._grid.setContentsMargins(0, 0, 0, 0)
        self._grid.setSpacing(0)

        # Applies it to the widget
        self._container.setLayout(self._grid)

        # Sets up the slots
        for slot in self.slot_map.values():
            # We don't even add the item so that i doesn't take space
            if not slot.spawn_visible:
                continue

            expression_item = self.create_slot_item(slot)
            self._grid.addItem(expression_item, slot.row, slot.column)
            self._slot_visible_map[slot] = True

        # Applies the alignment specified in the grid slot configuration
        for slot in self.slot_map.values():
            if not slot.spawn_visible:
                continue

            item = self._grid.itemAt(slot.row, slot.column)
            if item is None:
                raise ValueError(f"The (row, column) accessed slot ({slot.name}) is None.")
                
            self._grid.setAlignment(item, slot.alignment)
            
        self.fix_column_stretch_factor()

        return self._container

    def fix_column_stretch_factor(self):
        """
        Locks the column stretch factor to zero, so that the items doesn't stretch
        when being added or deleted.
        If a new column is added (since Qt handles this part automatically)
        this function needs to be run again so ensure layout integrity.
        """
        for column in range(self._grid.columnCount()):
            self._grid.setColumnStretchFactor(column, 0)
        
    def add_group_item(self, slot: ExpressionGridSlot):
        expression_item = self.create_slot_item(slot)
        
        self._grid.addItem(expression_item, slot.row, slot.column)
        self.fix_column_stretch_factor()

        self._slot_visible_map[slot] = True

    def remove_group_item(self, slot: ExpressionGridSlot):
        expression_item = self._grid.itemAt(slot.row, slot.column)
        
        if expression_item is None:
            return
        
        self._grid.removeItem(expression_item)
        cast(QGraphicsWidget, expression_item).deleteLater()
        
        self._slot_visible_map[slot] = False
  
    def slot_at(self, row: int, column: int) -> ExpressionGridSlot | None:
        for _, slot in self.slot_map.items():
            if row == slot.row and column == slot.column:
                return slot
            
        return None

    def get_neighbor_container(self, current_container: Self, key: str):
        # Finds the slot that represents the current_container
        current_slot = None
        for slot in self.slot_map.values():
            if self._grid.itemAt(slot.row, slot.column) == current_container:
                current_slot = slot
                break
                
        if not current_slot:
            return None

        # Moves to the next/before column
        target_col = current_slot.column + (1 if key == Qt.Key.Key_Right else -1)
        target_slot = self.slot_at(current_slot.row, target_col)
        
        if target_slot:
            return self._grid.itemAt(target_slot.row, target_slot.column)
        return None

class AnchorType(enum.Enum):
    ITEM = enum.auto()
    LAYOUT = enum.auto()

class AnchorTarget():
    def __init__(self, type: AnchorType, name: str = "layout"):
        self.type = type
        self.name = name

    def is_layout(self) -> bool:
        return self.type == AnchorType.LAYOUT

    @classmethod
    def as_item(cls, name: str) -> Self:
        return cls(AnchorType.ITEM, name)

    @classmethod
    def as_layout(cls) -> Self:
        return cls(AnchorType.LAYOUT)
    
class ExpressionAnchorRule():
    """
    Generalizes the way of setting anchors between different targets.
    If there's common edges set, they'll be used instead of first and
    second edges.
    """
    
    def __init__(self,
        first_target: AnchorTarget,
        second_target: AnchorTarget,
        first_edge: Qt.AnchorPoint | None = None,
        second_edge: Qt.AnchorPoint | None = None,
        common_edges: tuple[Qt.AnchorPoint, ...] | None = None
    ):
        self.first_target = first_target
        self.second_target = second_target
        self.first_edge = first_edge
        self.second_edge = second_edge
        self.common_edges = common_edges

    @classmethod
    def as_specific(
        cls,
        first_target: AnchorTarget,
        second_target: AnchorTarget,
        first_edge: Qt.AnchorPoint,
        second_edge: Qt.AnchorPoint
    ) -> Self:
        return cls(first_target, second_target, first_edge=first_edge, second_edge=second_edge)

    @classmethod
    def as_common(
        cls,
        first_target: AnchorTarget,
        second_target: AnchorTarget,
        *common_edges: Qt.AnchorPoint
    ) -> Self:
        return cls(first_target, second_target, common_edges=common_edges)

class ExpressionAnchor(ExpressionGroup[ExpressionGroupSlot]):
    """
    Creates a anchor to hold multiple expressions in a structured manner.

    If the slot type is a structure, then a StaticExpressionUnit will be
    used to represent it, otherwise a ExpressionContainer will be used.

    In order for this expression to work, at least one item must be anchored
    to the layout, otherwise the layout can't calculate its own size.
    """

    def __init__(self, 
        slots: tuple[ExpressionGroupSlot, ...],
        rules: tuple[ExpressionAnchorRule, ...],
        margins: QMarginsF = QMarginsF(0, 0, 0, 0),
        parent = None
    ):
        super().__init__(slots, margins=margins, parent=parent)
        self.rules = rules
        self._anchor_items: Dict[str, QGraphicsWidget] = {}

    def deleteLater(self):
        """
        We have to delete the layout by removing it from the container, this is
        needed to avoid dependencies being accessed on the Python side even
        though they don't existe anymore on the C++ side, causing the application
        to suddenly crash.
        """

        if hasattr(self, "_container") and self._container is not None:
            self._container.hide()
            # Destroys the QGraphicsAnchorLayout C++ object and the way of acessing the danling pointers
            self._container.setLayout(cast(QGraphicsLayout, None)) # Type-cast to avoid pyrefly's wrong accusation

        return super().deleteLater()


    def create_contained_expression(self, parent_widget: QGraphicsWidget) -> QGraphicsWidget:
        self._container = QGraphicsWidget(parent=parent_widget)

        """
        We have to set this avoid the layout misleading the widget to grow more that it shoud.
        Since te graphic anchor layout will default to a maximum size of QWIDGETSIZE_MAX, it
        gives this reference when the default Preferred size policy of a QGraphicsWidget asks
        for how its size should be through sizeHint. If we don 't set this, this widget will
        grow like a QGraphicsGridLayout with column stretch when delenting items afetr it
        inside a ExpressionContainer
        """
        self._container.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

        self._anchor = QGraphicsAnchorLayout(self._container)
        self._anchor.setContentsMargins(0, 0, 0, 0)
        self._anchor.setSpacing(0)

        self._container.setLayout(self._anchor)

        has_layout_anchoring = any([rule.first_target.is_layout() or rule.second_target.is_layout() for rule in self.rules])
        if not has_layout_anchoring:
            raise ValueError("In order for the expression anchor to work, it's need to have, at least, one item anchored to the layout")
        
        def resolve_target(target: AnchorTarget) -> QGraphicsWidget | QGraphicsAnchorLayout:
            if target.is_layout():
                return self._anchor
            
            if target.name not in self._anchor_items:
                slot = self.slot(target.name)
                if slot is None:
                    raise ValueError("The target slot you're trying to anchor doesn't exist.")
                    
                self._anchor_items[target.name] = self.create_slot_item(slot, parent=self._container)    
            
            return self._anchor_items[target.name]

        for rule in self.rules:            
            first_target_item = resolve_target(rule.first_target)
            second_target_item = resolve_target(rule.second_target)

            if rule.common_edges is not None:
                for common_edge in rule.common_edges:
                    self._anchor.addAnchor(first_target_item, common_edge, second_target_item, common_edge)
            else:
                if rule.first_edge is None or rule.second_edge is None:
                    raise ValueError(f"An rule containing target {rule.first_target.name} and target {rule.second_target.name} doesn't any edges.")
                
                self._anchor.addAnchor(first_target_item, rule.first_edge, second_target_item, rule.second_edge)

        return self._container
    
    def remove_group_item(self, slot: ExpressionGroupSlot):
        pass

    def add_group_item(self, slot: ExpressionGroupSlot):
        pass


class Caret(QGraphicsWidget):
    def __init__(
        self,
        height: int,
        parent=None
    ):
        super().__init__(parent)
        wrapper_layout = QGraphicsLinearLayout(parent=self)
        wrapper_layout.setSpacing(0)
        wrapper_layout.setContentsMargins(DEFAULT_CARET_MARGINS.left(), DEFAULT_CARET_MARGINS.top(), DEFAULT_CARET_MARGINS.right(), DEFAULT_CARET_MARGINS.bottom())
        
        # Setting up caret
        self._caret_holder = QGraphicsWidget(parent=self)

        self._caret_rect = QGraphicsRectItem(0, 0, DEFAULT_CARET_WIDTH, height, parent=self._caret_holder)
        self._caret_rect.setBrush(Qt.GlobalColor.black)
        self._caret_rect.setPen(Qt.PenStyle.NoPen)

        self._caret_holder.setMinimumSize(DEFAULT_CARET_WIDTH, height)
        self._caret_holder.setPreferredSize(DEFAULT_CARET_WIDTH, height)
        self._caret_holder.setMaximumSize(DEFAULT_CARET_WIDTH, height)

        self._caret_holder.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

        wrapper_layout.addItem(self._caret_holder)
        
        self.setLayout(wrapper_layout)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

        self._blink_timer = QTimer()
        self._blink_timer.timeout.connect(self._toggle_visibility)
        self._blink_timer.setInterval(500)

    def _toggle_visibility(self):
        self._caret_rect.setVisible(not self._caret_rect.isVisible())

    def stat_blinking(self): 
        self._caret_rect.setVisible(True)
        self._blink_timer.start()

    def stop_blinking(self):
        self._blink_timer.stop()
        self._caret_rect.setVisible(False)

    def is_blinking(self):
        return self._blink_timer.isActive()

class ExpressionContainer(QGraphicsWidget):
    """
    An expression container can only accept another expression container if it's housed
    inside an expression unit.
    """
    def __init__(
        self,
        root: bool,
        font_family: DefaultFontFamily = DefaultFontFamily.NEWCM10_MATH,
        font_size: int = -1,
        parent = None,
    ):
        super().__init__(parent)
        self.root = root
        self.font_family = font_family
        self.font_size = font_size
        
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setFiltersChildEvents(True)
        
        # Saving the last caret index to having the user go back to it when focusing on the container again
        self._last_caret_index = -1

        font = self.font_family.create_font(self.font_size)
        font_metrics = QFontMetricsF(font)
        line_height = font_metrics.height()
        char_width = font_metrics.horizontalAdvance("0")

        """
        We don't want the slot's height to be too small. So we can either use it or
        we get the max value between the height of a font char or the width of a
        reference usual input
        """
        square_size = max(line_height, char_width)
        self.empty_cell_minimum_size = QSizeF(square_size/2, square_size)

        if not self.root:
            self.setMinimumSize(self.empty_cell_minimum_size)
    
        self._eq_layout = QGraphicsLinearLayout()
        self._eq_layout.setSpacing(0)
        self._eq_layout.setContentsMargins(0, 0, 0, 0)

        self.setLayout(self._eq_layout)

        self.populated_border_size = QSizeF(0, 0)
        # The border will only be painted when the container isn't a root for the expression environment
        self.border = QGraphicsRectItem(self) # The default size of a rect is width: 0, height: 0
        self.border_pen = QPen(Qt.GlobalColor.gray, 1, Qt.PenStyle.DashLine)
        self.border.setPen(self.border_pen)
        self.geometryChanged.connect(self.update_border) # Updates the border when the widget expands    

    def update_border(self):
        if self.root:
            return

        if self._eq_layout.count() > 0:
            buffer_size = self.populated_border_size
        else: # Otherwise, just draws a placeholder container
            buffer_size = self.empty_cell_minimum_size

        self.border.setRect(0, 0, buffer_size.width(), buffer_size.height())

    def focusInEvent(self, event):
        match event.reason():
            # Since an expression container must only have MouseClick focus policy, we can comment it out
            # case Qt.FocusReason.TabFocusReason: pass
            # case Qt.FocusReason.BacktabFocusReason: pass

            # We can also comment this out since we handle this on the sceneEventfilter
            # case Qt.FocusReason.MouseFocusReason: pass

            # This reason arises from the forwarding of focus by the EquationView
            case Qt.FocusReason.OtherFocusReason:
                """
                The first condition shouldn't happen? I mean, how would the contents be edited when the container is out of focus?
                But we'll support just in case...
                """
                if self._last_caret_index > self._eq_layout.count():
                    self._move_caret_to(0)
                else:
                    self._move_caret_to(0 if self._last_caret_index == -1 else self._last_caret_index)

        return super().focusInEvent(event)

    def focusOutEvent(self, event):
        old_caret_index = self._find_current_caret_index()

        if old_caret_index != -1:
            self._destroy_caret(old_caret_index)

        return super().focusOutEvent(event)

    def _find_layout_item_index(self, item: QGraphicsWidget) -> int:
        for i in range(self._eq_layout.count()):
            if self._eq_layout.itemAt(i) is item:
                return i

        return -1
    
    def _find_current_caret_index(self) -> int:
        for i in range(self._eq_layout.count()):
            if isinstance(self._eq_layout.itemAt(i), Caret):
                return i

        return -1

    def _update_last_caret_index(self):
        self._last_caret_index = self._find_current_caret_index()

    def _move_caret_to(self, index: int, current_caret_index: int = -1):
        if current_caret_index != -1:
            old_caret_item = self._eq_layout.itemAt(current_caret_index)
            if old_caret_item is None:
                raise ValueError(f"When trying to move the caret, the old caret item accessed by index was wrongfully None.")
            
            self._eq_layout.removeItem(old_caret_item)
            self._eq_layout.insertItem(index, old_caret_item)
            self._eq_layout.setAlignment(old_caret_item, Qt.AlignmentFlag.AlignVCenter)
        else:
            caret = Caret(
                int(self.empty_cell_minimum_size.height()), # Font-based height
                parent=self
            )
            self._eq_layout.insertItem(index, caret)
            self._eq_layout.setAlignment(caret, Qt.AlignmentFlag.AlignVCenter)
            caret.stat_blinking()
        
        self._last_caret_index = index
    
    def _destroy_caret(self, old_caret_index):
        caret = self._eq_layout.itemAt(old_caret_index)
        if caret is None:
            return

        if isinstance(caret, Caret):
            caret.stop_blinking()
            self._eq_layout.removeItem(caret)
            caret.deleteLater()
    
    # Takes care of caret inserting by mouse click
    def sceneEventFilter(self, watched, event):
        if not isinstance(watched, QGraphicsWidget):
            return super().sceneEventFilter(watched, event)
        
        if isinstance(event, QGraphicsSceneMouseEvent) and not isinstance(watched, Caret):
            """
            We process the caret logic in here because we have the most accuracy on the mouse coordinates.
            Otherwise, the user can press on (x, y) and release on (x', y').
            """
            if event.type() == QEvent.Type.GraphicsSceneMousePress:
                layout_item_index = self._find_layout_item_index(watched)
                                       
                # We have to NOT consume the event, so that we can reach the items that do have information.
                if layout_item_index == -1:
                    return False

                layout_item_index = self._find_layout_item_index(watched)
                
                scene_mouse_click_pos = event.scenePos() # Click pos relative to the scene
                layout_click_pos = self.mapFromScene(scene_mouse_click_pos) # Click pos relative to the layout
                clicked_item_geometry = watched.geometry()
                
                clicked_item_width = clicked_item_geometry.width()
                clicked_item_center_x = clicked_item_geometry.center().x()
                layout_click_pos_x = layout_click_pos.x()
                
                left_percentage = DEFAULT_CARET_LEFT_FOCUS_PERCENTAGE

                left_percentage_width = (left_percentage/100)*clicked_item_width
                right_percentage_width = clicked_item_width - left_percentage_width

                item_x_zero = clicked_item_center_x - clicked_item_width/2
                left_bound = item_x_zero + left_percentage_width
                right_bound = left_bound + right_percentage_width

                # Check if the user has clicked on some percentage of the left side or the right side of an expression unit
                if item_x_zero <= layout_click_pos_x <= left_bound:
                    caret_insert_index = layout_item_index
                    self._move_caret_to(caret_insert_index, current_caret_index=self._find_current_caret_index())
                elif left_bound < layout_click_pos_x <= right_bound:
                    caret_insert_index = min(self._eq_layout.count(), layout_item_index + 1)
                    self._move_caret_to(caret_insert_index, current_caret_index=self._find_current_caret_index())

            # Process caret logic when releasing the 
            if event.type() == QEvent.Type.GraphicsSceneMouseRelease:
                return True

        return super().sceneEventFilter(watched, event)


    def _add_item(self, item: QGraphicsWidget):
        """
        Always add a item to the first row and the last column + 1
        """
        current_caret_index = self._find_current_caret_index()

        """
        Hiding the item and then showing it later fixes the item flickering when adding it.
        This bug was seen for the first time on Ubuntu 26.04.1 LTS on wayland
        """
        item.hide()
        
        self._eq_layout.insertItem(current_caret_index, item)
        self._eq_layout.setAlignment(item, Qt.AlignmentFlag.AlignVCenter)

        item.show()
        
        self._update_last_caret_index()

    def keyPressEvent(self, event) -> None:
        if not isinstance(event, QKeyEvent):
            return

        if not event.type() == QEvent.Type.KeyPress:
            return
            
        key_code = event.key()
        # Mapped key, converted from key_code to str. Should be used for conditionals
        mapped_key = QKeySequence(key_code).toString()
        
        # Should be used for differentiation between upper and lower cased letters
        key_text = event.text()

        modifiers = QGuiApplication.keyboardModifiers()
        
        # First check for modifiers

        if Qt.KeyboardModifier.AltModifier == modifiers and key_code == Qt.Key.Key_S:
            summation = SummationExpression(self)
            self._add_item(summation)
            return
    
        if Qt.KeyboardModifier.AltModifier == modifiers and key_code == Qt.Key.Key_P:
            summation = ProductExpression(self)
            self._add_item(summation)
            return
        
        # Then check only key without modifiers
        if key_code in QT_NUMBER_KEYS:
            number = NumberExpression(mapped_key)
            self._add_item(number)
            return
        
        if key_code in QT_LETTER_KEYS:
            variable = VariableExpression(key_text)
            self._add_item(variable)
            return

        if key_code in QT_BASIC_ARITHMETIC_KEYS:
            variable = BasicArithmeticExpression(key_text)
            self._add_item(variable)
            return

        if key_code in QT_PUNCTUATIONS_KEYS:
            variable = DecimalSeparatorExpression(key_text)
            self._add_item(variable)
            return

        if key_code == Qt.Key.Key_Slash:
            fraction = FractionExpression()
            self._add_item(fraction)
            return

        if key_code == Qt.Key.Key_Backspace:
            current_caret_index = self._find_current_caret_index()

            if current_caret_index > 0:
                remove_index = current_caret_index - 1
                item_to_remove = self._eq_layout.itemAt(remove_index)
                
                # First we have to move the caret when the index is still available, then we delete the item
                self._move_caret_to(remove_index, current_caret_index=current_caret_index)
                
                self._eq_layout.removeItem(cast(QGraphicsWidget, item_to_remove))

                cast(QGraphicsWidget, item_to_remove).deleteLater()

            return
            
        # Navigations with key
        if key_code == Qt.Key.Key_Left:
            new_caret_index = max(0, self._find_current_caret_index() - 1)
            self._move_caret_to(new_caret_index, current_caret_index=self._find_current_caret_index())
            return
            
        if key_code == Qt.Key.Key_Right:
            new_caret_index = min(self._eq_layout.count(), self._find_current_caret_index() + 1)
            self._move_caret_to(new_caret_index, current_caret_index=self._find_current_caret_index())
            return

        return super().keyPressEvent(event)

@register_expression(Expression.DECIMAL_SEPARATOR)
class DecimalSeparatorExpression(StaticExpressionUnit):

    def __init__(self, symbol: str, parent = None):
        super().__init__(
            symbol,
            DefaultFontFamily.NEWCM10_MATH,
            MATH_TEXT_DEFAULT_FONT_SIZE,
            parent=parent
        )

    def generate_math_output(self) -> str:
        return ""


@register_expression(Expression.ADDITION, Expression.SUBTRACTION, Expression.MULTIPLICATION, Expression.DIVISION)
class BasicArithmeticExpression(StaticExpressionUnit):

    def __init__(self, symbol: str, parent = None):
        super().__init__(
            symbol,
            DefaultFontFamily.NEWCM10_MATH,
            MATH_TEXT_DEFAULT_FONT_SIZE,
            margins=DEFAULT_ARITHMETIC_OPERATOR_MARGINS,
            parent=parent
        )

    def generate_math_output(self) -> str:
        return ""

@register_expression(Expression.NUMBER)
class NumberExpression(ExpressionGrid):

    def __init__(self, symbol: str, parent = None):
        super().__init__(
            (
                ExpressionGridSlot(
                    "number", 
                    1, 0, 
                    GroupSlotType.STRUCTURE, 
                    symbol=symbol
                ),
                ExpressionGridSlot(
                    "exponent",
                    0, 1,
                    GroupSlotType.INPUT,
                    nature=GroupSlotNature.CAN_BE_HIDDEN,
                    spawn_visible=False,
                ),
                ExpressionGridSlot(
                    "index",
                    2, 1,
                    GroupSlotType.INPUT,
                    nature=GroupSlotNature.CAN_BE_HIDDEN,
                    spawn_visible=False,
                )

            ),
            parent=parent
        )

    def generate_math_output(self) -> str:
        return ""

@register_expression(Expression.VARIABLE)
class VariableExpression(ExpressionGrid):

    def __init__(self, symbol: str, parent = None):
        super().__init__(
            (
                ExpressionGridSlot(
                    "variable", 
                    1, 0, 
                    GroupSlotType.STRUCTURE, 
                    symbol=symbol
                ),
                ExpressionGridSlot(
                    "exponent",
                    0, 1,
                    GroupSlotType.INPUT,
                    nature=GroupSlotNature.CAN_BE_HIDDEN,
                    spawn_visible=False
                ),
                ExpressionGridSlot(
                    "index",
                    2, 1,
                    GroupSlotType.INPUT,
                    nature=GroupSlotNature.CAN_BE_HIDDEN,
                    spawn_visible=False
                )
            ),
            parent=parent
        )
    
    def generate_math_output(self) -> str:
        return ""

@register_expression(Expression.FRACTION)
class FractionExpression(ExpressionAnchor):

    def __init__(self, parent = None):
        super().__init__(
            # Slots
            (
                ExpressionGroupSlot(
                    "separator", 
                    GroupSlotType.STRUCTURE,
                    symbol="―"
                ),
                ExpressionGroupSlot("numerator", GroupSlotType.INPUT),
                ExpressionGroupSlot("denominator", GroupSlotType.INPUT)
            ),
            # Rules
            (   
                # Left and right separator
                ExpressionAnchorRule.as_common(
                    AnchorTarget.as_item("separator"), AnchorTarget.as_layout(),
                    Qt.AnchorPoint.AnchorLeft, Qt.AnchorPoint.AnchorRight
                ),

                # Numerator
                ExpressionAnchorRule.as_common(
                    AnchorTarget.as_item("numerator"), AnchorTarget.as_layout(),
                    Qt.AnchorPoint.AnchorTop
                ),

                ExpressionAnchorRule.as_specific(
                    AnchorTarget.as_item("numerator"), AnchorTarget.as_item("separator"),
                    Qt.AnchorPoint.AnchorBottom, Qt.AnchorPoint.AnchorTop
                ),

                ExpressionAnchorRule.as_common(
                    AnchorTarget.as_item("numerator"), AnchorTarget.as_item("separator"),
                    Qt.AnchorPoint.AnchorHorizontalCenter
                ),

                # Demoninator
                ExpressionAnchorRule.as_common(
                    AnchorTarget.as_item("denominator"), AnchorTarget.as_layout(),
                    Qt.AnchorPoint.AnchorBottom
                ),

                ExpressionAnchorRule.as_specific(
                    AnchorTarget.as_item("denominator"), AnchorTarget.as_item("separator"),
                    Qt.AnchorPoint.AnchorTop, Qt.AnchorPoint.AnchorBottom
                ),

                ExpressionAnchorRule.as_common(
                    AnchorTarget.as_item("denominator"), AnchorTarget.as_item("separator"),
                    Qt.AnchorPoint.AnchorHorizontalCenter
                ),
            ),
            parent=parent
        )

    def generate_math_output(self) -> str:
        return ""

@register_expression(Expression.SUMMATION)
class SummationExpression(ExpressionAnchor):

    def __init__(self, parent = None):
        super().__init__(
            # Slots
            (
                ExpressionGroupSlot(
                    "sigma",
                    GroupSlotType.STRUCTURE,
                    symbol="∑", font_size=MATH_TEXT_BIG_OPERATOR_FONT_SIZE,
                ),
                ExpressionGroupSlot("upper_limit", GroupSlotType.INPUT),
                ExpressionGroupSlot("lower_limit", GroupSlotType.INPUT),
                ExpressionGroupSlot("argument", GroupSlotType.INPUT),
            ),
            # Rules
            (   
                # Summation letter
                ExpressionAnchorRule.as_common(
                    AnchorTarget.as_item("sigma"), AnchorTarget.as_layout(), 
                    Qt.AnchorPoint.AnchorLeft
                ),
                # Upper limit
                ExpressionAnchorRule.as_common(
                    AnchorTarget.as_item("upper_limit"), AnchorTarget.as_layout(), 
                    Qt.AnchorPoint.AnchorTop
                ),
                ExpressionAnchorRule.as_specific(
                    AnchorTarget.as_item("upper_limit"), AnchorTarget.as_item("sigma"),
                    Qt.AnchorPoint.AnchorBottom, Qt.AnchorPoint.AnchorTop
                ),
                ExpressionAnchorRule.as_common(
                    AnchorTarget.as_item("upper_limit"), AnchorTarget.as_item("sigma"), 
                    Qt.AnchorPoint.AnchorHorizontalCenter
                ),
    
                # Lower limit
                ExpressionAnchorRule.as_common(
                    AnchorTarget.as_item("lower_limit"), AnchorTarget.as_layout(), 
                    Qt.AnchorPoint.AnchorBottom
                ),
                ExpressionAnchorRule.as_specific(
                    AnchorTarget.as_item("lower_limit"), AnchorTarget.as_item("sigma"),
                    Qt.AnchorPoint.AnchorTop, Qt.AnchorPoint.AnchorBottom
                ),
                ExpressionAnchorRule.as_common(
                    AnchorTarget.as_item("lower_limit"), AnchorTarget.as_item("sigma"), 
                    Qt.AnchorPoint.AnchorHorizontalCenter
                ),
                # Argument
                ExpressionAnchorRule.as_common(
                    AnchorTarget.as_item("argument"), AnchorTarget.as_layout(), 
                    Qt.AnchorPoint.AnchorRight
                ),
                ExpressionAnchorRule.as_specific(
                    AnchorTarget.as_item("argument"), AnchorTarget.as_item("sigma"),
                    Qt.AnchorPoint.AnchorLeft, Qt.AnchorPoint.AnchorRight
                ),
                ExpressionAnchorRule.as_common(
                    AnchorTarget.as_item("argument"), AnchorTarget.as_item("sigma"), 
                    Qt.AnchorPoint.AnchorVerticalCenter
                ),
            ),
            margins=DEFAULT_SUMMATION_OPERATOR_MARGINS,
            parent=parent
        )
    
    def generate_math_output(self) -> str:
        return ""

@register_expression(Expression.PRODUCT)
class ProductExpression(ExpressionAnchor):

    def __init__(self, parent = None):
        super().__init__(
            # Slots
            (
                ExpressionGroupSlot(
                    "pi",
                    GroupSlotType.STRUCTURE,
                    symbol="∏", font_size=MATH_TEXT_BIG_OPERATOR_FONT_SIZE
                ),
                ExpressionGroupSlot("upper_limit", GroupSlotType.INPUT),
                ExpressionGroupSlot("lower_limit", GroupSlotType.INPUT),
                ExpressionGroupSlot("argument", GroupSlotType.INPUT),
            ),
            # Rules
            (   
                # Pi letter
                ExpressionAnchorRule.as_common(
                    AnchorTarget.as_item("pi"), AnchorTarget.as_layout(), 
                    Qt.AnchorPoint.AnchorLeft
                ),
                # Upper limit
                ExpressionAnchorRule.as_common(
                    AnchorTarget.as_item("upper_limit"), AnchorTarget.as_layout(), 
                    Qt.AnchorPoint.AnchorTop
                ),
                ExpressionAnchorRule.as_specific(
                    AnchorTarget.as_item("upper_limit"), AnchorTarget.as_item("pi"),
                    Qt.AnchorPoint.AnchorBottom, Qt.AnchorPoint.AnchorTop
                ),
                ExpressionAnchorRule.as_common(
                    AnchorTarget.as_item("upper_limit"), AnchorTarget.as_item("pi"), 
                    Qt.AnchorPoint.AnchorHorizontalCenter
                ),
                # Lower limit
                ExpressionAnchorRule.as_common(
                    AnchorTarget.as_item("lower_limit"), AnchorTarget.as_layout(), 
                    Qt.AnchorPoint.AnchorBottom
                ),
                ExpressionAnchorRule.as_specific(
                    AnchorTarget.as_item("lower_limit"), AnchorTarget.as_item("pi"),
                    Qt.AnchorPoint.AnchorTop, Qt.AnchorPoint.AnchorBottom
                ),
                ExpressionAnchorRule.as_common(
                    AnchorTarget.as_item("lower_limit"), AnchorTarget.as_item("pi"), 
                    Qt.AnchorPoint.AnchorHorizontalCenter
                ),
                # Argument
                ExpressionAnchorRule.as_common(
                    AnchorTarget.as_item("argument"), AnchorTarget.as_layout(), 
                    Qt.AnchorPoint.AnchorRight
                ),
                ExpressionAnchorRule.as_specific(
                    AnchorTarget.as_item("argument"), AnchorTarget.as_item("pi"),
                    Qt.AnchorPoint.AnchorLeft, Qt.AnchorPoint.AnchorRight
                ),
                ExpressionAnchorRule.as_common(
                    AnchorTarget.as_item("argument"), AnchorTarget.as_item("pi"), 
                    Qt.AnchorPoint.AnchorVerticalCenter
                ),
            ),
            margins=DEFAULT_SUMMATION_OPERATOR_MARGINS,
            parent=parent
        )
    
    def generate_math_output(self) -> str:
        return ""

class EquationScene(QGraphicsScene):
    def __init__(self, parent):
        super().__init__(parent)

        self.setBackgroundBrush(QBrush(Qt.GlobalColor.white))

        # Creates the layout that will hold the equations
        self.root_expression_container = ExpressionContainer(True)
        self.addItem(self.root_expression_container)

        self.root_expression_container.geometryChanged.connect(self._sync_scene_rect)
        self._sync_scene_rect()

    """
    Every time the root_expression_containter changes, this wil update and make sure that
    the continuity of the layout doens't break. To achieve that, we'll expand/shrink 
    the sceneRect to match the root expression container and also add a small padding so
    the borders/cursors aren't clipped at the edges
    """
    def _sync_scene_rect(self):
        rect = self.root_expression_container.sceneBoundingRect()
        self.setSceneRect(rect.adjusted(-10, -10, 10, 10))

        # Automatically scroll the view to keep the active focusItem (or cursor) visible
        focus_item = self.focusItem()
        if focus_item is not None:
            focus_item.ensureVisible(QRectF(), 20, 20)

class EquationView(QGraphicsView):

    def __init__(self, parent):
        super().__init__(
            EquationScene(parent), 
            parent = parent,

        )
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setRenderHint(QPainter.RenderHint.Antialiasing) # We want crispy clear text ;)

        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)

    """
    Forwards tab focus to the root expression container through tab.
    Since we we'll custom handle the focus on the ExpressionContainer and only
    allow MouseClick focus policy, we'll also handle the "way out" with tab
    out of the root expression container.
    """
    def focusInEvent(self, event):
        scene = cast(EquationScene, self.scene())
        scene.setFocusItem(scene.root_expression_container)
        return super().focusInEvent(event)
