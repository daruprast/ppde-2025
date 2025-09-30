import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
import matplotlib.dates as mdates
import numpy as np
import pandas as pd
import threading
import time
from datetime import datetime, timedelta


class DataVisualizer:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Data Visualizer - Aplikasi Visualisasi Data")
        self.root.geometry("1200x800")
        self.root.configure(bg="white")

        # State/variables
        self.current_data: pd.DataFrame | None = None
        self.annotations = []
        self.realtime_data = []
        self.max_points = 50

        # Build UI
        self.setup_ui()
        self.setup_plot()  # creates canvas + toolbar first
        self.setup_controls()
        self.setup_data_controls()
        self.setup_export_controls()
        self.setup_interactive_features()
        self.setup_theme_controls()
        self.setup_status_bar()

        # Menu + shortcuts
        self.create_menu_bar()
        self.setup_keyboard_shortcuts()

        # Window close
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

        # Initial render
        self.update_plot()
        self.update_status("Ready - Load data or use function generator")

    # ----------------------
    # Layout & Plot Canvas
    # ----------------------
    def setup_ui(self):
        main_frame = tk.Frame(self.root, bg="white")
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Left control panel
        self.control_frame = tk.Frame(main_frame, bg="lightblue", width=280)
        self.control_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        self.control_frame.pack_propagate(False)

        title_label = tk.Label(
            self.control_frame,
            text="KONTROL VISUALISASI",
            font=("Arial", 14, "bold"),
            bg="lightblue",
        )
        title_label.pack(pady=20)

        # Right plot panel
        self.plot_frame = tk.Frame(main_frame, bg="white")
        self.plot_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

    def setup_plot(self):
        self.fig = Figure(figsize=(8, 6), dpi=100)
        self.ax = self.fig.add_subplot(111)

        # Canvas
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.plot_frame)
        self.canvas.draw()
        self.canvas.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        # Toolbar
        self.toolbar = NavigationToolbar2Tk(self.canvas, self.plot_frame)
        self.toolbar.update()

    # ----------------------
    # Function plot controls
    # ----------------------
    def setup_controls(self):
        # Variables
        self.frequency = tk.DoubleVar(value=1.0)
        self.amplitude = tk.DoubleVar(value=1.0)
        self.phase = tk.DoubleVar(value=0.0)

        # Frekuensi
        freq_label = tk.Label(self.control_frame, text="Frekuensi:", font=("Arial", 12, "bold"), bg="lightblue")
        freq_label.pack(pady=(10, 5))
        tk.Scale(self.control_frame, from_=0.1, to=5.0, resolution=0.1, orient=tk.HORIZONTAL,
                 variable=self.frequency, command=self.on_parameter_change, length=220, bg="lightblue").pack(pady=2)
        self.freq_value_label = tk.Label(self.control_frame, text=f"Nilai: {self.frequency.get()}", font=("Arial", 10), bg="lightblue")
        self.freq_value_label.pack()

        # Amplitudo
        amp_label = tk.Label(self.control_frame, text="Amplitudo:", font=("Arial", 12, "bold"), bg="lightblue")
        amp_label.pack(pady=(10, 5))
        tk.Scale(self.control_frame, from_=0.1, to=3.0, resolution=0.1, orient=tk.HORIZONTAL,
                 variable=self.amplitude, command=self.on_parameter_change, length=220, bg="lightblue").pack(pady=2)
        self.amp_value_label = tk.Label(self.control_frame, text=f"Nilai: {self.amplitude.get()}", font=("Arial", 10), bg="lightblue")
        self.amp_value_label.pack()

        # Phase
        phase_label = tk.Label(self.control_frame, text="Phase:", font=("Arial", 12, "bold"), bg="lightblue")
        phase_label.pack(pady=(10, 5))
        tk.Scale(self.control_frame, from_=0.0, to=6.28, resolution=0.1, orient=tk.HORIZONTAL,
                 variable=self.phase, command=self.on_parameter_change, length=220, bg="lightblue").pack(pady=2)
        self.phase_value_label = tk.Label(self.control_frame, text=f"Nilai: {self.phase.get()}", font=("Arial", 10), bg="lightblue")
        self.phase_value_label.pack()

        # Jenis fungsi
        func_label = tk.Label(self.control_frame, text="Jenis Fungsi:", font=("Arial", 12, "bold"), bg="lightblue")
        func_label.pack(pady=(15, 5))
        self.function_type = tk.StringVar(value="sin")
        function_combo = ttk.Combobox(self.control_frame, textvariable=self.function_type,
                                      values=["sin", "cos", "tan", "exp", "log"], state="readonly", width=18)
        function_combo.pack(pady=2)
        function_combo.bind("<<ComboboxSelected>>", self.on_function_change)

        # Warna/style garis
        color_label = tk.Label(self.control_frame, text="Warna Garis:", font=("Arial", 12, "bold"), bg="lightblue")
        color_label.pack(pady=(15, 5))
        self.line_color = tk.StringVar(value="blue")
        color_combo = ttk.Combobox(self.control_frame, textvariable=self.line_color,
                                   values=["blue", "red", "green", "orange", "purple", "brown", "pink"],
                                   state="readonly", width=18)
        color_combo.pack(pady=2)
        color_combo.bind("<<ComboboxSelected>>", self.on_style_change)

        style_label = tk.Label(self.control_frame, text="Style Garis:", font=("Arial", 12, "bold"), bg="lightblue")
        style_label.pack(pady=(10, 5))
        self.line_style = tk.StringVar(value="-")
        style_combo = ttk.Combobox(self.control_frame, textvariable=self.line_style,
                                   values=["-", "--", "-.", ":", "o-", "s-", "^-"], state="readonly", width=18)
        style_combo.pack(pady=2)
        style_combo.bind("<<ComboboxSelected>>", self.on_style_change)

        width_label = tk.Label(self.control_frame, text="Ketebalan Garis:", font=("Arial", 12, "bold"), bg="lightblue")
        width_label.pack(pady=(10, 5))
        self.line_width = tk.DoubleVar(value=2.0)
        tk.Scale(self.control_frame, from_=0.5, to=5.0, resolution=0.5, orient=tk.HORIZONTAL,
                 variable=self.line_width, command=self.on_style_change, length=220, bg="lightblue").pack(pady=2)

    def on_parameter_change(self, _value=None):
        self.freq_value_label.config(text=f"Nilai: {self.frequency.get()}")
        self.amp_value_label.config(text=f"Nilai: {self.amplitude.get()}")
        self.phase_value_label.config(text=f"Nilai: {round(self.phase.get(), 2)}")
        self.update_plot()

    def on_function_change(self, _event=None):
        self.update_plot()

    def on_style_change(self, _value=None):
        # If theme style combobox used, apply it here (set in setup_theme_controls)
        if hasattr(self, "plot_style"):
            try:
                plt.style.use(self.plot_style.get())
            except Exception:
                pass

        # Redraw
        if self.current_data is not None and hasattr(self, "plot_type"):
            self.plot_data_advanced()
        else:
            self.update_plot()

    # ----------------------
    # Basic function plotting
    # ----------------------
    def update_plot(self):
        # Safe defaults when controls not yet created
        freq = getattr(self, "frequency", tk.DoubleVar(value=1.0)).get()
        amp = getattr(self, "amplitude", tk.DoubleVar(value=1.0)).get()
        phase = getattr(self, "phase", tk.DoubleVar(value=0.0)).get()
        func_type = getattr(self, "function_type", tk.StringVar(value="sin")).get()
        color = getattr(self, "line_color", tk.StringVar(value="blue")).get()
        style = getattr(self, "line_style", tk.StringVar(value="-")).get()
        width = getattr(self, "line_width", tk.DoubleVar(value=2.0)).get()

        self.ax.clear()

        x = np.linspace(0, 10, 100)
        try:
            if func_type == "sin":
                y = amp * np.sin(freq * x + phase)
                title = f"y = {amp} × sin({freq}x + {round(phase, 2)})"
            elif func_type == "cos":
                y = amp * np.cos(freq * x + phase)
                title = f"y = {amp} × cos({freq}x + {round(phase, 2)})"
            elif func_type == "tan":
                y = amp * np.tan(freq * x + phase)
                y = np.clip(y, -10, 10)
                title = f"y = {amp} × tan({freq}x + {round(phase, 2)})"
            elif func_type == "exp":
                y = amp * np.exp(freq * (x - 5) + phase)
                y = np.clip(y, 0, 100)
                title = f"y = {amp} × exp({freq}(x-5) + {round(phase, 2)})"
            elif func_type == "log":
                y = amp * np.log(freq * x + 1) + phase
                title = f"y = {amp} × log({freq}x + 1) + {round(phase, 2)}"
            else:
                y = amp * np.sin(freq * x + phase)
                title = f"y = {amp} × sin({freq}x + {round(phase, 2)})"
        except Exception:
            y = amp * np.sin(freq * x + phase)
            title = f"y = {amp} × sin({freq}x + {round(phase, 2)})"

        # Allow shorthand styles with markers like 'o-', 's-', '^-'
        marker = None
        if style in ("o-", "s-", "^-"):
            marker = style[0]
            style = "-"
        self.ax.plot(x, y, linestyle=style, color=color, linewidth=width, marker=marker)
        self.ax.set_title(title, fontsize=14)
        self.ax.set_xlabel("X", fontsize=12)
        self.ax.set_ylabel("Y", fontsize=12)
        self.ax.grid(True, alpha=0.3)
        self.ax.set_ylim(-max(3.5, amp * 1.5 + 1), max(3.5, amp * 1.5 + 1))
        self.fig.tight_layout()
        self.canvas.draw()

    # ----------------------
    # Data I/O and plotting
    # ----------------------
    def setup_data_controls(self):
        # Separator
        tk.Frame(self.control_frame, height=2, bg="darkblue").pack(fill=tk.X, pady=15)

        data_label = tk.Label(self.control_frame, text="VISUALISASI DATA", font=("Arial", 14, "bold"), bg="lightblue")
        data_label.pack(pady=5)

        tk.Button(self.control_frame, text="Load Data CSV", font=("Arial", 11, "bold"),
                  command=self.load_data, bg="orange", fg="white", width=20).pack(pady=4)

        tk.Button(self.control_frame, text="Generate Sample Data", font=("Arial", 11),
                  command=self.generate_sample_data, bg="green", fg="white", width=20).pack(pady=4)

        self.data_info_label = tk.Label(self.control_frame, text="Belum ada data dimuat", font=("Arial", 9),
                                        bg="lightblue", wraplength=240, justify=tk.LEFT)
        self.data_info_label.pack(pady=6)

        # Plot type control
        plot_type_label = tk.Label(self.control_frame, text="Jenis Plot:", font=("Arial", 12, "bold"), bg="lightblue")
        plot_type_label.pack(pady=(8, 3))
        self.plot_type = tk.StringVar(value="line")
        plot_type_combo = ttk.Combobox(self.control_frame, textvariable=self.plot_type,
                                       values=["line", "scatter", "bar", "histogram", "box"], state="readonly", width=18)
        plot_type_combo.pack(pady=2)
        plot_type_combo.bind("<<ComboboxSelected>>", self.on_plot_type_change)

        # Multiple subplot option
        self.use_subplot = tk.BooleanVar(value=False)
        tk.Checkbutton(self.control_frame, text="Gunakan Multiple Subplot", variable=self.use_subplot,
                       command=self.toggle_subplot, font=("Arial", 10), bg="lightblue").pack(pady=8)

        # Real-time controls
        realtime_label = tk.Label(self.control_frame, text="Real-time Simulation:", font=("Arial", 12, "bold"), bg="lightblue")
        realtime_label.pack(pady=(10, 3))

        self.realtime_active = tk.BooleanVar(value=False)
        self.realtime_btn = tk.Button(self.control_frame, text="Start Real-time", font=("Arial", 11),
                                      command=self.toggle_realtime, bg="red", fg="white", width=20)
        self.realtime_btn.pack(pady=4)

        speed_label = tk.Label(self.control_frame, text="Update Speed (ms):", font=("Arial", 10), bg="lightblue")
        speed_label.pack(pady=(6, 2))
        self.update_speed = tk.IntVar(value=500)
        tk.Scale(self.control_frame, from_=100, to=2000, resolution=100, orient=tk.HORIZONTAL,
                 variable=self.update_speed, length=200, bg="lightblue").pack(pady=2)

    def on_plot_type_change(self, _event=None):
        if self.current_data is not None:
            self.plot_data_advanced()
        else:
            messagebox.showwarning("Peringatan", "Muat data terlebih dahulu!")

    def toggle_subplot(self):
        if self.current_data is None:
            messagebox.showwarning("Peringatan", "Muat data terlebih dahulu!")
            self.use_subplot.set(False)
            return
        if self.use_subplot.get():
            self.setup_subplot()
        else:
            self.setup_single_plot()

    def setup_single_plot(self):
        self.fig.clear()
        self.ax = self.fig.add_subplot(111)
        self.plot_data_advanced()

    def setup_subplot(self):
        if self.current_data is None:
            return
        self.fig.clear()
        numeric_columns = self.current_data.select_dtypes(include=[np.number]).columns
        n_cols = len(numeric_columns)
        if n_cols < 2:
            messagebox.showinfo("Info", "Minimal 2 kolom numerik diperlukan untuk subplot")
            self.use_subplot.set(False)
            self.setup_single_plot()
            return

        if n_cols == 2:
            rows, cols = 1, 2
        elif n_cols in (3, 4):
            rows, cols = 2, 2
        else:
            rows, cols = 2, 3

        n_plots = min(n_cols, 6)
        for i in range(n_plots):
            ax = self.fig.add_subplot(rows, cols, i + 1)
            col = numeric_columns[i]
            if i % 4 == 0:
                ax.plot(self.current_data[col], color='blue', linewidth=1.5)
                ax.set_title(f'Line: {col}')
            elif i % 4 == 1:
                ax.hist(self.current_data[col].dropna(), bins=20, alpha=0.7, color='green')
                ax.set_title(f'Histogram: {col}')
            elif i % 4 == 2:
                ax.boxplot(self.current_data[col].dropna())
                ax.set_title(f'Box: {col}')
            else:
                if len(numeric_columns) > 1:
                    ax.scatter(self.current_data[numeric_columns[0]], self.current_data[col], alpha=0.6)
                    ax.set_title(f'Scatter: {col}')
            ax.grid(True, alpha=0.3)

        self.fig.tight_layout()
        self.canvas.draw()

    def load_data(self):
        self.update_status("Loading data...")
        file_path = filedialog.askopenfilename(title="Pilih file CSV",
                                               filetypes=[("CSV files", "*.csv"), ("All files", "*.*")])
        if not file_path:
            self.update_status("Ready")
            return
        try:
            # Read CSV
            df = pd.read_csv(file_path)

            # Try to auto-parse date-like columns
            parsed_cols = self._detect_and_parse_date_columns(df)
            self.current_data = df

            rows, cols = self.current_data.shape
            parsed_text = f"\nParsed tanggal: {', '.join(parsed_cols)}" if parsed_cols else ""
            self.data_info_label.config(text=f"Data dimuat:\n{rows} baris, {cols} kolom\nFile: {file_path.split('/')[-1]}{parsed_text}")
            self.update_status(f"Data loaded: {rows} rows")
            self.plot_data()
        except Exception as e:
            messagebox.showerror("Error", f"Gagal membaca file:\n{str(e)}")
            self.update_status("Error loading data")

    def _detect_and_parse_date_columns(self, df: pd.DataFrame):
        """Detect columns that look like dates and parse them to datetime.
        Returns list of parsed column names.
        """
        parsed = []
        if df is None or df.empty:
            return parsed

        # Heuristic 1: column names containing date/time keywords
        name_candidates = []
        for c in df.columns:
            if not isinstance(c, str):
                continue
            cl = c.lower()
            if any(k in cl for k in ["date", "time", "timestamp", "datetime"]):
                name_candidates.append(c)

        # Heuristic 2: try object columns as candidates
        obj_cols = df.select_dtypes(include=["object"]).columns.tolist()
        candidates = list(dict.fromkeys(name_candidates + obj_cols))

        for col in candidates:
            try:
                series = pd.to_datetime(df[col], errors='coerce', utc=False, format=None)
                # Accept if at least 70% non-null after parsing
                non_null_ratio = series.notna().mean() if len(series) else 0
                if non_null_ratio >= 0.7:
                    df[col] = series
                    parsed.append(col)
            except Exception:
                continue

        return parsed

    def generate_sample_data(self):
        dates = pd.date_range(start='2023-01-01', end='2023-12-31', freq='D')
        trend = np.linspace(100, 200, len(dates))
        seasonal = 30 * np.sin(2 * np.pi * np.arange(len(dates)) / 365.25)
        noise = np.random.normal(0, 15, len(dates))
        sales = trend + seasonal + noise

        temp_base = 25 + 10 * np.sin(2 * np.pi * np.arange(len(dates)) / 365.25)
        temp_noise = np.random.normal(0, 5, len(dates))
        temperature = temp_base + temp_noise

        self.current_data = pd.DataFrame({
            'Date': dates,
            'Sales': sales,
            'Temperature': temperature,
            'Category_A': sales * 0.6 + np.random.normal(0, 10, len(dates)),
            'Category_B': sales * 0.4 + np.random.normal(0, 8, len(dates))
        })

        rows, cols = self.current_data.shape
        self.data_info_label.config(text=f"Sample data dibuat:\n{rows} baris, {cols} kolom\nData penjualan tahunan")
        self.plot_data()

    def plot_data(self):
        # Keep compatibility; advanced handles all
        self.plot_data_advanced()

    # Advanced plotting with types and color schemes
    def plot_data_advanced(self):
        if not self.validate_data_requirements():
            return

        def _plot():
            start_time = time.time()
            self.update_status("Plotting data...")

            self.ax.clear()
            numeric_columns = self.current_data.select_dtypes(include=[np.number]).columns
            date_columns = self.current_data.select_dtypes(include=['datetime64']).columns
            plot_type = self.plot_type.get()
            colors = self.get_colors(len(numeric_columns))

            if plot_type == "line":
                if len(date_columns) > 0 and len(numeric_columns) > 0:
                    date_col = date_columns[0]
                    for i, col in enumerate(numeric_columns[:3]):
                        self.ax.plot(self.current_data[date_col], self.current_data[col],
                                     color=colors[i], label=col, linewidth=2)
                    self.ax.set_xlabel('Tanggal')
                    self.ax.legend()
                elif len(numeric_columns) >= 1:
                    col = numeric_columns[0]
                    self.ax.plot(self.current_data[col], color=colors[0], linewidth=2)
                    self.ax.set_xlabel('Index')
                    self.ax.set_ylabel(col)

            elif plot_type == "scatter":
                if len(numeric_columns) >= 2:
                    x_col, y_col = numeric_columns[0], numeric_columns[1]
                    self.ax.scatter(self.current_data[x_col], self.current_data[y_col],
                                    alpha=0.6, s=50, c=[colors[0]])
                    self.ax.set_xlabel(x_col)
                    self.ax.set_ylabel(y_col)

            elif plot_type == "bar":
                if len(numeric_columns) >= 1:
                    col = numeric_columns[0]
                    data_sample = self.current_data[col].head(20)
                    self.ax.bar(range(len(data_sample)), data_sample, color=colors[0])
                    self.ax.set_xlabel('Index')
                    self.ax.set_ylabel(col)

            elif plot_type == "histogram":
                if len(numeric_columns) >= 1:
                    col = numeric_columns[0]
                    self.ax.hist(self.current_data[col].dropna(), bins=30, alpha=0.7,
                                 color=colors[0], edgecolor='black')
                    self.ax.set_xlabel(col)
                    self.ax.set_ylabel('Frekuensi')

            elif plot_type == "box":
                if len(numeric_columns) >= 1:
                    data_to_plot = [self.current_data[col].dropna() for col in numeric_columns[:5]]
                    labels = numeric_columns[:5].tolist()
                    bp = self.ax.boxplot(data_to_plot, labels=labels, patch_artist=True)
                    for patch, color in zip(bp['boxes'], colors):
                        patch.set_facecolor(color)
                    self.ax.set_ylabel('Nilai')

            # X-axis date formatting
            if 'date_col' in locals():
                self.ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m'))
                self.ax.xaxis.set_major_locator(mdates.MonthLocator(interval=2))
                plt.setp(self.ax.xaxis.get_majorticklabels(), rotation=45)

            self.ax.set_title(f'{plot_type.title()} Plot')
            if self.show_grid.get():
                self.ax.grid(True, alpha=0.3)
            self.fig.tight_layout()
            self.canvas.draw()

            self.update_performance_info(start_time)
            self.update_status("Plot ready")

        self.safe_execute(_plot, "Failed to plot data")

    # ----------------------
    # Export/Save controls
    # ----------------------
    def setup_export_controls(self):
        tk.Frame(self.control_frame, height=2, bg="darkblue").pack(fill=tk.X, pady=15)
        export_label = tk.Label(self.control_frame, text="EXPORT & SAVE", font=("Arial", 14, "bold"), bg="lightblue")
        export_label.pack(pady=5)

        tk.Button(self.control_frame, text="Save Plot", font=("Arial", 11, "bold"),
                  command=self.save_plot, bg="purple", fg="white", width=20).pack(pady=4)

        format_label = tk.Label(self.control_frame, text="Format:", font=("Arial", 10), bg="lightblue")
        format_label.pack(pady=(6, 2))
        self.export_format = tk.StringVar(value="png")
        format_combo = ttk.Combobox(self.control_frame, textvariable=self.export_format,
                                    values=["png", "jpg", "pdf", "svg", "eps"], state="readonly", width=18)
        format_combo.pack(pady=2)

        dpi_label = tk.Label(self.control_frame, text="Resolusi (DPI):", font=("Arial", 10), bg="lightblue")
        dpi_label.pack(pady=(6, 2))
        self.dpi_setting = tk.IntVar(value=300)
        tk.Scale(self.control_frame, from_=100, to=600, resolution=50, orient=tk.HORIZONTAL,
                 variable=self.dpi_setting, length=200, bg="lightblue").pack(pady=2)

        tk.Button(self.control_frame, text="Export Data CSV", font=("Arial", 11),
            command=self.export_data_csv, bg="brown", fg="white", width=20).pack(pady=4)

    def save_plot(self):
        format_ext = self.export_format.get()
        dpi = self.dpi_setting.get()
        file_path = filedialog.asksaveasfilename(title="Simpan Plot", defaultextension=f".{format_ext}",
                                                 filetypes=[(f"{format_ext.upper()} files", f"*.{format_ext}"), ("All files", "*.*")])
        if file_path:
            try:
                self.fig.savefig(file_path, dpi=dpi, bbox_inches='tight', facecolor='white', edgecolor='none')
                messagebox.showinfo("Berhasil", f"Plot berhasil disimpan ke:\n{file_path}\nResolusi: {dpi} DPI")
            except Exception as e:
                messagebox.showerror("Error", f"Gagal menyimpan plot:\n{str(e)}")

    def export_data_csv(self):
        if self.current_data is None:
            messagebox.showwarning("Peringatan", "Tidak ada data untuk diekspor!")
            return
        file_path = filedialog.asksaveasfilename(title="Export Data ke CSV", defaultextension=".csv",
                                                 filetypes=[("CSV files", "*.csv"), ("All files", "*.*")])
        if file_path:
            try:
                self.current_data.to_csv(file_path, index=False)
                messagebox.showinfo("Berhasil", f"Data berhasil diekspor ke:\n{file_path}")
            except Exception as e:
                messagebox.showerror("Error", f"Gagal mengekspor data:\n{str(e)}")

    # ----------------------
    # Interactive features & annotations
    # ----------------------
    def setup_interactive_features(self):
        self.annotations = []
        self.interactive_mode = tk.BooleanVar(value=False)
        tk.Checkbutton(self.control_frame, text="Mode Interaktif (Click to Annotate)",
                       variable=self.interactive_mode, command=self.toggle_interactive,
                       font=("Arial", 10), bg="lightblue", wraplength=240, justify=tk.LEFT).pack(pady=6)
        tk.Button(self.control_frame, text="Clear Annotations", font=("Arial", 10), command=self.clear_annotations,
                  bg="gray", fg="white", width=20).pack(pady=4)

    def toggle_interactive(self):
        if self.interactive_mode.get():
            self.click_cid = self.canvas.mpl_connect('button_press_event', self.on_plot_click)
        else:
            if hasattr(self, 'click_cid'):
                self.canvas.mpl_disconnect(self.click_cid)

    def on_plot_click(self, event):
        if not self.interactive_mode.get() or event.inaxes != self.ax:
            return
        x, y = event.xdata, event.ydata
        if x is None or y is None:
            return
        annotation_text = f'({x:.2f}, {y:.2f})'
        annotation = self.ax.annotate(
            annotation_text,
            xy=(x, y),
            xytext=(10, 10),
            textcoords='offset points',
            bbox=dict(boxstyle='round,pad=0.3', facecolor='yellow', alpha=0.7),
            arrowprops=dict(arrowstyle='->', connectionstyle='arc3,rad=0'),
        )
        self.annotations.append(annotation)
        self.canvas.draw()

    def clear_annotations(self):
        for ann in self.annotations:
            try:
                ann.remove()
            except Exception:
                pass
        self.annotations = []
        self.canvas.draw()

    # ----------------------
    # Themes & styles
    # ----------------------
    def setup_theme_controls(self):
        theme_label = tk.Label(self.control_frame, text="TEMA & STYLE", font=("Arial", 14, "bold"), bg="lightblue")
        theme_label.pack(pady=(12, 6))

        style_label = tk.Label(self.control_frame, text="Plot Style:", font=("Arial", 10), bg="lightblue")
        style_label.pack(pady=(4, 2))
        self.plot_style = tk.StringVar(value="default")
        style_combo = ttk.Combobox(self.control_frame, textvariable=self.plot_style,
                                   values=["default", "ggplot", "seaborn", "classic", "dark_background"],
                                   state="readonly", width=18)
        style_combo.pack(pady=2)
        style_combo.bind("<<ComboboxSelected>>", self.on_style_change)

        color_scheme_label = tk.Label(self.control_frame, text="Color Scheme:", font=("Arial", 10), bg="lightblue")
        color_scheme_label.pack(pady=(6, 2))
        self.color_scheme = tk.StringVar(value="default")
        color_combo = ttk.Combobox(self.control_frame, textvariable=self.color_scheme,
                                   values=["default", "viridis", "plasma", "inferno", "cool", "warm"],
                                   state="readonly", width=18)
        color_combo.pack(pady=2)
        color_combo.bind("<<ComboboxSelected>>", self.on_color_scheme_change)

        self.show_grid = tk.BooleanVar(value=True)
        tk.Checkbutton(self.control_frame, text="Show Grid", variable=self.show_grid,
                       command=self.update_grid, font=("Arial", 10), bg="lightblue").pack(pady=4)

    def on_color_scheme_change(self, _event=None):
        if self.current_data is not None:
            self.plot_data_advanced()
        else:
            self.update_plot()

    def update_grid(self):
        if hasattr(self, 'ax'):
            self.ax.grid(self.show_grid.get(), alpha=0.3)
            self.canvas.draw()

    def get_colors(self, n_colors: int):
        scheme = self.color_scheme.get()
        if scheme == "default":
            base = ['blue', 'red', 'green', 'orange', 'purple', 'brown']
            return base[:max(1, min(n_colors, len(base)))]
        try:
            cmap = plt.cm.get_cmap(scheme)
            return [cmap(i / max(1, n_colors - 1)) for i in range(n_colors)]
        except Exception:
            base = ['blue', 'red', 'green', 'orange', 'purple', 'brown']
            return base[:max(1, min(n_colors, len(base)))]

    # ----------------------
    # Status bar & performance
    # ----------------------
    def setup_status_bar(self):
        self.status_bar = tk.Frame(self.root, bg="gray", height=28)
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)
        self.status_bar.pack_propagate(False)

        self.status_label = tk.Label(self.status_bar, text="Ready", bg="gray", fg="white", font=("Arial", 10))
        self.status_label.pack(side=tk.LEFT, padx=10, pady=4)

        self.perf_label = tk.Label(self.status_bar, text="", bg="gray", fg="white", font=("Arial", 10))
        self.perf_label.pack(side=tk.RIGHT, padx=10, pady=4)

    def update_status(self, message: str):
        self.status_label.config(text=message)
        self.root.update_idletasks()

    def update_performance_info(self, start_time: float):
        end_time = time.time()
        duration_ms = (end_time - start_time) * 1000.0
        self.perf_label.config(text=f"Render time: {duration_ms:.1f}ms")

    # ----------------------
    # Menu, shortcuts, helpers
    # ----------------------
    def create_menu_bar(self):
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)

        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="Load Data CSV", command=self.load_data, accelerator="Ctrl+O")
        file_menu.add_command(label="Generate Sample", command=self.generate_sample_data, accelerator="Ctrl+G")
        file_menu.add_separator()
        file_menu.add_command(label="Save Plot", command=self.save_plot, accelerator="Ctrl+S")
        file_menu.add_command(label="Export Data", command=self.export_data_csv, accelerator="Ctrl+E")
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.on_closing, accelerator="Ctrl+Q")

        view_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="View", menu=view_menu)
        view_menu.add_checkbutton(label="Show Grid", variable=self.show_grid, command=self.update_grid)
        view_menu.add_checkbutton(label="Interactive Mode", variable=self.interactive_mode, command=self.toggle_interactive)
        view_menu.add_checkbutton(label="Multiple Subplot", variable=self.use_subplot, command=self.toggle_subplot)
        view_menu.add_separator()
        view_menu.add_command(label="Clear Annotations", command=self.clear_annotations)
        view_menu.add_command(label="Reset View", command=self.reset_view)

        tools_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Tools", menu=tools_menu)
        tools_menu.add_checkbutton(label="Real-time Mode", variable=self.realtime_active, command=self.toggle_realtime)
        tools_menu.add_separator()
        tools_menu.add_command(label="Statistics", command=self.show_statistics)
        tools_menu.add_command(label="Data Info", command=self.show_data_info)

        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Help", menu=help_menu)
        help_menu.add_command(label="Keyboard Shortcuts", command=self.show_shortcuts)
        help_menu.add_command(label="About", command=self.show_about)

    def setup_keyboard_shortcuts(self):
        self.root.bind('<Control-o>', lambda e: self.load_data())
        self.root.bind('<Control-g>', lambda e: self.generate_sample_data())
        self.root.bind('<Control-s>', lambda e: self.save_plot())
        self.root.bind('<Control-e>', lambda e: self.export_data_csv())
        self.root.bind('<Control-q>', lambda e: self.on_closing())
        self.root.bind('<F5>', lambda e: self.refresh_plot())
        self.root.bind('<Escape>', lambda e: self.clear_annotations())

    def reset_view(self):
        if hasattr(self, 'ax'):
            self.ax.relim()
            self.ax.autoscale()
            self.canvas.draw()

    def refresh_plot(self):
        if self.current_data is not None:
            self.plot_data_advanced()
        else:
            self.update_plot()

    def show_statistics(self):
        if self.current_data is None:
            messagebox.showwarning("Peringatan", "Tidak ada data untuk ditampilkan statistiknya!")
            return
        numeric_columns = self.current_data.select_dtypes(include=[np.number]).columns
        if len(numeric_columns) == 0:
            messagebox.showinfo("Info", "Tidak ada kolom numerik dalam data!")
            return

        stats_window = tk.Toplevel(self.root)
        stats_window.title("Statistik Data")
        stats_window.geometry("600x400")
        stats_window.configure(bg="white")

        text_frame = tk.Frame(stats_window)
        text_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        stats_text = tk.Text(text_frame, wrap=tk.WORD, font=("Courier", 10))
        scrollbar = tk.Scrollbar(text_frame)
        stats_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        stats_text.config(yscrollcommand=scrollbar.set)
        scrollbar.config(command=stats_text.yview)

        stats_info = "STATISTIK DATA\n" + "=" * 50 + "\n\n"
        stats_info += f"Jumlah baris: {len(self.current_data)}\n"
        stats_info += f"Jumlah kolom: {len(self.current_data.columns)}\n\n"
        for col in numeric_columns:
            stats_info += f"KOLOM: {col}\n" + "-" * 30 + "\n"
            data_col = self.current_data[col].dropna()
            stats_info += f"Count: {len(data_col)}\n"
            stats_info += f"Mean: {data_col.mean():.4f}\n"
            stats_info += f"Std: {data_col.std():.4f}\n"
            stats_info += f"Min: {data_col.min():.4f}\n"
            stats_info += f"25%: {data_col.quantile(0.25):.4f}\n"
            stats_info += f"50%: {data_col.median():.4f}\n"
            stats_info += f"75%: {data_col.quantile(0.75):.4f}\n"
            stats_info += f"Max: {data_col.max():.4f}\n\n"

        stats_text.insert(tk.END, stats_info)
        stats_text.config(state=tk.DISABLED)

    def show_data_info(self):
        if self.current_data is None:
            messagebox.showwarning("Peringatan", "Tidak ada data yang dimuat!")
            return
        rows, cols = self.current_data.shape
        numeric_cols = len(self.current_data.select_dtypes(include=[np.number]).columns)
        text_cols = len(self.current_data.select_dtypes(include=['object']).columns)
        info = f"""INFORMASI DATA:
Dimensi: {rows} baris × {cols} kolom
Kolom numerik: {numeric_cols}
Kolom teks: {text_cols}

KOLOM YANG TERSEDIA:
{', '.join(self.current_data.columns.tolist())}

SAMPLE DATA (5 baris pertama):
{self.current_data.head().to_string()}"""
        messagebox.showinfo("Informasi Data", info)

    def show_shortcuts(self):
        shortcuts = """KEYBOARD SHORTCUTS:

Ctrl+O - Load Data CSV
Ctrl+G - Generate Sample Data
Ctrl+S - Save Plot
Ctrl+E - Export Data CSV
Ctrl+Q - Exit Application
F5 - Refresh Plot
Esc - Clear Annotations

MOUSE INTERACTION:
- Click pada plot (saat Interactive Mode aktif) untuk menambah annotation
- Gunakan toolbar untuk zoom, pan, dan navigasi plot"""
        messagebox.showinfo("Keyboard Shortcuts", shortcuts)

    def show_about(self):
        about_text = """DATA VISUALIZER v1.0

Aplikasi visualisasi data interaktif yang dibuat dengan:
- Python 3.x
- Tkinter (GUI Framework)
- Matplotlib (Plotting Library)
- NumPy & Pandas (Data Processing)

Fitur Utama:
✓ Visualisasi fungsi matematika real-time
✓ Import dan visualisasi data CSV
✓ Multiple plot types (line, scatter, bar, histogram, box)
✓ Real-time data simulation
✓ Interactive annotations
✓ Export plot dalam berbagai format
✓ Multiple themes dan color schemes

Developed for educational purposes."""
        messagebox.showinfo("About Data Visualizer", about_text)

    def on_closing(self):
        if hasattr(self, 'realtime_active') and self.realtime_active.get():
            self.realtime_active.set(False)
        if messagebox.askokcancel("Exit", "Apakah Anda yakin ingin keluar?"):
            self.root.destroy()

    # ----------------------
    # Real-time simulation
    # ----------------------
    def toggle_realtime(self):
        if not self.realtime_active.get():
            self.realtime_active.set(True)
            self.realtime_btn.config(text="Stop Real-time", bg="green")
            self.start_realtime_thread()
        else:
            self.realtime_active.set(False)
            self.realtime_btn.config(text="Start Real-time", bg="red")

    def start_realtime_thread(self):
        def update_loop():
            while self.realtime_active.get():
                timestamp = len(self.realtime_data)
                value1 = 50 + 20 * np.sin(timestamp * 0.1) + np.random.normal(0, 5)
                value2 = 30 + 15 * np.cos(timestamp * 0.15) + np.random.normal(0, 3)
                value3 = 40 + 10 * np.sin(timestamp * 0.08) + np.random.normal(0, 4)
                self.realtime_data.append({'timestamp': timestamp, 'sensor1': value1, 'sensor2': value2, 'sensor3': value3})
                if len(self.realtime_data) > self.max_points:
                    self.realtime_data.pop(0)
                self.root.after(0, self.update_realtime_plot)
                time.sleep(self.update_speed.get() / 1000.0)

        thread = threading.Thread(target=update_loop, daemon=True)
        thread.start()

    def update_realtime_plot(self):
        if not self.realtime_data:
            return
        timestamps = [d['timestamp'] for d in self.realtime_data]
        sensor1 = [d['sensor1'] for d in self.realtime_data]
        sensor2 = [d['sensor2'] for d in self.realtime_data]
        sensor3 = [d['sensor3'] for d in self.realtime_data]
        self.ax.clear()
        self.ax.plot(timestamps, sensor1, 'b-', label='Sensor 1', linewidth=2)
        self.ax.plot(timestamps, sensor2, 'r-', label='Sensor 2', linewidth=2)
        self.ax.plot(timestamps, sensor3, 'g-', label='Sensor 3', linewidth=2)
        self.ax.set_title('Real-time Sensor Data')
        self.ax.set_xlabel('Time')
        self.ax.set_ylabel('Value')
        self.ax.legend()
        self.ax.grid(True, alpha=0.3)
        if len(timestamps) > 10:
            self.ax.set_xlim(timestamps[-self.max_points], timestamps[-1])
        self.canvas.draw()

    # ----------------------
    # Error handling helpers
    # ----------------------
    def safe_execute(self, func, error_message="An error occurred"):
        try:
            return func()
        except Exception as e:
            messagebox.showerror("Error", f"{error_message}\n\nTechnical details:\n{str(e)}")
            self.update_status(f"Error: {error_message}")
            return None

    def validate_data_requirements(self, min_numeric_cols: int = 1) -> bool:
        if self.current_data is None:
            messagebox.showwarning("Data Required", "Please load or generate data first!")
            return False
        numeric_columns = self.current_data.select_dtypes(include=[np.number]).columns
        if len(numeric_columns) < min_numeric_cols:
            messagebox.showwarning("Insufficient Data", f"At least {min_numeric_cols} numeric column(s) required!")
            return False
        return True


if __name__ == "__main__":
    root = tk.Tk()
    app = DataVisualizer(root)
    root.mainloop()
