import wx
import re

class MainFrame(wx.Frame):
    
    def __init__(self, screen_dimensions: tuple[float, float]):
        dimension = (int(screen_dimensions[0] * 0.3), int(screen_dimensions[0] * 0.45))
        super().__init__(
            None,
            title="Kalkulator",
            size=dimension,
            style=wx.DEFAULT_FRAME_STYLE ^ wx.RESIZE_BORDER,
        )
        self.CenterOnScreen()
        self.SetBackgroundColour(wx.Colour(3, 1, 50))

        self.frame_sizer = wx.BoxSizer(wx.VERTICAL)


        self.makeEquationHolder(self.frame_sizer)
        self.makeKeyboardHolder(self.frame_sizer)
        
        self.SetSizer(self.frame_sizer)


    def makeEquationHolder(self, frame_sizer: wx.BoxSizer):
        self.equation_panel = wx.Panel(self)
        self.equation_panel.SetWindowStyle(wx.WANTS_CHARS) # tells wxWidgets: "I want character-level key input here."
        self.equation_panel.SetBackgroundColour(wx.WHITE)
        self.equation_panel.SetCanFocus(True)
        self.equation_sizer = wx.BoxSizer(wx.HORIZONTAL)

         # Make sure the panel can get keyboard focus
        # self.equation_panel.SetFocusable(True)

        self.equation_panel.Bind(wx.EVT_CHAR, self.on_key_down) # This one differentiates between lowercased and uppercased letters while EVT_KEY_DOWN doesn't
        self.equation_panel.Bind(wx.EVT_KEY_DOWN, self.on_key_down) # This one will be used to combinations such as Ctrl+C, Ctrl+V, Ctrl+Shift+X, etc...
        # self.equation_panel.Bind(wx.EVT_CHAR_HOOK, self.on_key_down)  # useful to create global shortcuts using special keys like Ctrl, Alt, etc.
        
        # st = wx.TextCtrl(self.equation_panel, style=wx.TE_MULTILINE | wx.HSCROLL | wx.TE_DONTWRAP, value="Hello World!")
        # font = st.GetFont()
        # font.PointSize += 10
        # font = font.Bold()
        # st.SetFont(font)
        
        # equation_sizer.Add(st, proportion=1, flag=wx.EXPAND, border=0)
        self.equation_panel.SetSizer(self.equation_sizer)
        frame_sizer.Add(self.equation_panel, proportion=2, flag=wx.EXPAND)

    def makeKeyboardHolder(self, frame_sizer: wx.BoxSizer):
        self.keyboard_panel = wx.Panel(self)
        self.keyboard_panel.SetBackgroundColour(wx.RED)
        self.keyboard_panel.SetCanFocus(True)
        keyboard_sizer = wx.BoxSizer(wx.VERTICAL)

        self.keyboard_panel.SetSizer(keyboard_sizer)
        frame_sizer.Add(self.keyboard_panel, proportion=8, flag=wx.EXPAND)
        
    # Keyboard event handler called when a key is pressed on the equation panel
    def on_key_down(self, event: wx.KeyEvent):
        event_type = event.GetEventType()

        if event_type not in [wx.EVT_CHAR.typeId, wx.EVT_KEY_DOWN.typeId, wx.EVT_CHAR_HOOK.typeId]:
            return # Ignore other events
         
        if not event.GetEventObject() == self.equation_panel:
            return # Ignore events from other panels
        
        # Handle character input
        if event_type == wx.EVT_CHAR.typeId:
            char = chr(event.GetUnicodeKey()) if event.GetUnicodeKey() != wx.WXK_NONE else ''

            # Ignore non-alphanumeric characters like characters originally from "Ctrl+D"
            if not char.isalpha() and not char.isdigit():
                return
            
            print("Key pressed on EVT_CHAR:", char)
        
        # Handle key combinations like Ctrl+C, Ctrl+V, etc.
        elif event_type == wx.EVT_KEY_DOWN.typeId:
            char = chr(event.GetUnicodeKey()) if event.GetUnicodeKey() != wx.WXK_NONE else ''
            modifiers = event.GetModifiers()
            if modifiers == wx.MOD_CONTROL:
                if char == "C":
                    print("Ctrl+C pressed")
                elif char == "V":
                    print("Ctrl+V pressed")
                elif char == "X":
                    print("Ctrl+X pressed")
            # elif modifiers == wx.MOD_SHIFT:
            #     print("Shift pressed")
            #     if char == "A":
            #         print("Shift+A pressed")

        event.Skip()  # Let the event propagate if needed


if __name__ == "__main__":
    app = wx.App()
    screen_dimensions = wx.DisplaySize()
    frame = MainFrame(screen_dimensions)
    frame.Show()
    app.MainLoop()