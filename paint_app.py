import tkinter as tk
from tkinter import colorchooser, filedialog, messagebox
from PIL import Image, ImageDraw, ImageTk

# Palette & Layout Settings
BG_COLOR = "#C8A2A8"          # Matte dusty pink backdrop
BAR_COLOR = "#A9828A"         # Muted mauve-pink control bars
BTN_COLOR = "#8C5A65"         # Soft matte rose-berry buttons
BTN_HOVER = "#734650"         # Deeper matte plum-rose hover highlight
TEXT_COLOR = "#2B191E"        # Deep espresso-plum text for contrast on matte pink
FONT_STYLE = ("Verdana", 10, "bold")

QUICK_COLORS = ["#FFFFFF", "#D97706", "#DC2626", "#2563EB", "#16A34A", "#7C3AED"]

CANVAS_W = 800
CANVAS_H = 500
MAX_UNDOS = 15

# Initial Canvas State
current_color = "#D97706"
pen_size = 4
selected_tool = "brush"
start_x = start_y = None
last_x = last_y = None
preview_item = None
undo_stack = []

# Create root window before instantiating Tk variables
root_app = tk.Tk()
root_app.title("Amber Sketchpad")
root_app.geometry("920x720")
root_app.configure(bg=BG_COLOR)

shape_fill_toggle = tk.BooleanVar(master=root_app, value=True)

canvas_frame = tk.Frame(root_app, bg=BTN_COLOR, padx=3, pady=3)
canvas_frame.pack(padx=16, pady=12)

sketch_canvas = tk.Canvas(
    canvas_frame,
    width=CANVAS_W,
    height=CANVAS_H,
    bg="white",
    cursor="crosshair",
    highlightthickness=0,
)
sketch_canvas.pack()

pil_board = Image.new("RGB", (CANVAS_W, CANVAS_H), "white")
pil_drawer = ImageDraw.Draw(pil_board)
tk_board_image = None


def record_undo_state():
    undo_stack.append(pil_board.copy())
    if len(undo_stack) > MAX_UNDOS:
        undo_stack.pop(0)


def get_active_fill():
    return current_color if shape_fill_toggle.get() else None


def sort_rect_coords(ax, ay, bx, by):
    return min(ax, bx), min(ay, by), max(ax, bx), max(ay, by)


def build_triangle_points(ax, ay, bx, by):
    mid_x = (ax + bx) / 2
    return [(mid_x, ay), (bx, by), (ax, by)]


def stamp_dot(cx, cy, shade):
    half = pen_size / 2
    sketch_canvas.create_oval(
        cx - half,
        cy - half,
        cx + half,
        cy + half,
        fill=shade,
        outline=shade,
    )
    pil_drawer.ellipse(
        (cx - half, cy - half, cx + half, cy + half),
        fill=shade,
    )


def choose_custom_color():
    global current_color, selected_tool
    picked = colorchooser.askcolor(title="Choose Drawing Color")
    if picked[1] is not None:
        current_color = picked[1]
        selected_tool = "brush"
        color_btn.config(bg=current_color)


def use_quick_color(hex_val):
    global current_color, selected_tool
    current_color = hex_val
    if selected_tool == "eraser":
        selected_tool = "brush"
    color_btn.config(bg=current_color)


def set_active_tool(tool_id):
    global selected_tool
    selected_tool = tool_id


def change_pen_size(raw_val):
    global pen_size
    pen_size = int(float(raw_val))


def handle_mouse_down(event):
    global last_x, last_y, start_x, start_y
    record_undo_state()
    last_x, last_y = event.x, event.y
    start_x, start_y = event.x, event.y
    if selected_tool in ("brush", "eraser"):
        shade = "white" if selected_tool == "eraser" else current_color
        stamp_dot(event.x, event.y, shade)


def handle_mouse_drag(event):
    global last_x, last_y
    shade = "white" if selected_tool == "eraser" else current_color
    if selected_tool in ("brush", "eraser"):
        sketch_canvas.create_line(
            last_x,
            last_y,
            event.x,
            event.y,
            fill=shade,
            width=pen_size,
            capstyle=tk.ROUND,
            smooth=True,
        )
        pil_drawer.line(
            (last_x, last_y, event.x, event.y),
            fill=shade,
            width=pen_size,
        )
        half = pen_size / 2
        pil_drawer.ellipse(
            (event.x - half, event.y - half, event.x + half, event.y + half),
            fill=shade,
        )
        last_x, last_y = event.x, event.y
    else:
        draw_live_preview(event)


def draw_live_preview(event):
    global preview_item
    if preview_item is not None:
        sketch_canvas.delete(preview_item)
    fill_str = get_active_fill() or ""
    if selected_tool == "line":
        preview_item = sketch_canvas.create_line(
            start_x, start_y, event.x, event.y, fill=current_color, width=pen_size
        )
    elif selected_tool == "rectangle":
        preview_item = sketch_canvas.create_rectangle(
            start_x,
            start_y,
            event.x,
            event.y,
            outline=current_color,
            fill=fill_str,
            width=pen_size,
        )
    elif selected_tool == "oval":
        preview_item = sketch_canvas.create_oval(
            start_x,
            start_y,
            event.x,
            event.y,
            outline=current_color,
            fill=fill_str,
            width=pen_size,
        )
    elif selected_tool == "triangle":
        tri_pts = build_triangle_points(start_x, start_y, event.x, event.y)
        preview_item = sketch_canvas.create_polygon(
            tri_pts, outline=current_color, fill=fill_str, width=pen_size
        )


def handle_mouse_up(event):
    global preview_item
    if start_x is None:
        return
    fill_val = get_active_fill()
    x_min, y_min, x_max, y_max = sort_rect_coords(start_x, start_y, event.x, event.y)
    if selected_tool == "line":
        pil_drawer.line(
            (start_x, start_y, event.x, event.y), fill=current_color, width=pen_size
        )
    elif selected_tool == "rectangle":
        pil_drawer.rectangle(
            (x_min, y_min, x_max, y_max),
            outline=current_color,
            fill=fill_val,
            width=pen_size,
        )
    elif selected_tool == "oval":
        pil_drawer.ellipse(
            (x_min, y_min, x_max, y_max),
            outline=current_color,
            fill=fill_val,
            width=pen_size,
        )
    elif selected_tool == "triangle":
        tri_pts = build_triangle_points(start_x, start_y, event.x, event.y)
        pil_drawer.polygon(
            tri_pts, outline=current_color, fill=fill_val, width=pen_size
        )
    if selected_tool in ("line", "rectangle", "oval", "triangle"):
        preview_item = None
        refresh_canvas()


def refresh_canvas():
    global tk_board_image
    sketch_canvas.delete("all")
    tk_board_image = ImageTk.PhotoImage(pil_board)
    sketch_canvas.create_image(0, 0, anchor="nw", image=tk_board_image)


def perform_undo(event=None):
    global pil_board, pil_drawer, preview_item
    if not undo_stack:
        return
    pil_board = undo_stack.pop()
    pil_drawer = ImageDraw.Draw(pil_board)
    preview_item = None
    refresh_canvas()


def clear_canvas():
    global pil_board, pil_drawer, preview_item
    ok = messagebox.askyesno("Clear Canvas", "Wipe the entire drawing area?")
    if not ok:
        return
    record_undo_state()
    pil_board = Image.new("RGB", (CANVAS_W, CANVAS_H), "white")
    pil_drawer = ImageDraw.Draw(pil_board)
    preview_item = None
    refresh_canvas()


def open_image_file():
    global pil_board, pil_drawer
    file_path = filedialog.askopenfilename(
        filetypes=[("Supported Images", "*.png *.jpg *.jpeg *.bmp")]
    )
    if file_path:
        try:
            img_data = Image.open(file_path).convert("RGB")
            img_data = img_data.resize((CANVAS_W, CANVAS_H))
            record_undo_state()
            pil_board = img_data
            pil_drawer = ImageDraw.Draw(pil_board)
            refresh_canvas()
        except Exception as exc:
            messagebox.showerror("Load Failed", f"Could not open file:\n{exc}")


def save_image_file():
    target_path = filedialog.asksaveasfilename(
        defaultextension=".png",
        filetypes=[
            ("PNG File", "*.png"),
            ("JPEG File", "*.jpg"),
            ("BMP File", "*.bmp"),
        ],
    )
    if target_path:
        try:
            pil_board.save(target_path)
            messagebox.showinfo("Saved", "Your drawing has been saved.")
        except Exception as exc:
            messagebox.showerror("Save Failed", f"Could not save file:\n{exc}")


# Toolbars
def make_action_button(container, text_label, callback):
    return tk.Button(
        container,
        text=text_label,
        command=callback,
        bg=BTN_COLOR,
        fg="#FFFFFF",
        activebackground=BTN_HOVER,
        activeforeground="#FFFFFF",
        font=FONT_STYLE,
        relief="flat",
        padx=10,
        pady=4,
        cursor="hand2",
    )


upper_bar = tk.Frame(root_app, bg=BAR_COLOR, padx=10, pady=8)
upper_bar.pack(pady=(5, 0))

color_btn = make_action_button(upper_bar, "Color", choose_custom_color)
color_btn.pack(side="left", padx=4)

make_action_button(upper_bar, "Brush", lambda: set_active_tool("brush")).pack(
    side="left", padx=4
)
make_action_button(upper_bar, "Eraser", lambda: set_active_tool("eraser")).pack(
    side="left", padx=4
)
make_action_button(upper_bar, "Line", lambda: set_active_tool("line")).pack(
    side="left", padx=4
)
make_action_button(upper_bar, "Rectangle", lambda: set_active_tool("rectangle")).pack(
    side="left", padx=4
)
make_action_button(upper_bar, "Oval", lambda: set_active_tool("oval")).pack(
    side="left", padx=4
)
make_action_button(upper_bar, "Triangle", lambda: set_active_tool("triangle")).pack(
    side="left", padx=4
)

tk.Checkbutton(
    upper_bar,
    text="Fill shapes",
    variable=shape_fill_toggle,
    bg=BAR_COLOR,
    fg=TEXT_COLOR,
    font=FONT_STYLE,
    activebackground=BAR_COLOR,
    activeforeground=TEXT_COLOR,
    selectcolor="#F3E5E8",
).pack(side="left", padx=(10, 4))

lower_bar = tk.Frame(root_app, bg=BAR_COLOR, padx=10, pady=8)
lower_bar.pack(pady=(0, 5))

for color_hex in QUICK_COLORS:
    tk.Button(
        lower_bar,
        bg=color_hex,
        activebackground=color_hex,
        width=3,
        relief="flat",
        cursor="hand2",
        command=lambda c=color_hex: use_quick_color(c),
    ).pack(side="left", padx=3)

tk.Label(
    lower_bar,
    text="Pen Size:",
    bg=BAR_COLOR,
    fg=TEXT_COLOR,
    font=FONT_STYLE,
).pack(side="left", padx=(15, 3))

size_scale = tk.Scale(
    lower_bar,
    from_=1,
    to=80,
    orient="horizontal",
    command=change_pen_size,
    length=140,
    bg=BAR_COLOR,
    fg=TEXT_COLOR,
    troughcolor="#F3E5E8",
    highlightthickness=0,
)
size_scale.set(pen_size)
size_scale.pack(side="left", padx=3)

make_action_button(lower_bar, "Undo", perform_undo).pack(side="left", padx=4)
make_action_button(lower_bar, "Clear", clear_canvas).pack(side="left", padx=4)
make_action_button(lower_bar, "Open", open_image_file).pack(side="left", padx=4)
make_action_button(lower_bar, "Save", save_image_file).pack(side="left", padx=4)

# Event Bindings
sketch_canvas.bind("<Button-1>", handle_mouse_down)
sketch_canvas.bind("<B1-Motion>", handle_mouse_drag)
sketch_canvas.bind("<ButtonRelease-1>", handle_mouse_up)
root_app.bind("<Control-z>", perform_undo)

root_app.mainloop()
