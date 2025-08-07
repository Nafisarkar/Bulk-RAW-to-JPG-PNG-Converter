import customtkinter as ctk
from tkinter import filedialog, messagebox
import tkinter as tk
from tkinter import ttk
import os
import rawpy
from PIL import Image
from pathlib import Path
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import time

# Configuration constants
SUPPORTED_EXTENSIONS = ["RAW", "ARW"]  # Add more RAW formats as needed
OUTPUT_FORMATS = ["JPG", "PNG"]
MAX_WORKERS = os.cpu_count()  # Use all available CPU cores

# Global variables for application state
selected_files = []      # List of RAW files found in input folder
output_folder_path = ""  # Path to output folder (empty means same as input)
conversion_cancelled = False  # Flag to cancel conversion

def convert_single_image(image_path, output_folder, output_format, overwrite_all=True):
    """Convert a single RAW image to the specified format."""
    try:
        file_path = Path(image_path)
        
        # Read and process RAW image
        raw_image = rawpy.imread(str(image_path))
        rgb_image = raw_image.postprocess(use_camera_wb=True)
        raw_image.close()  # Free memory

        # Create output file path
        output_file = Path(output_folder) / f"{file_path.stem}.{output_format}"
        
        # Check if file exists and handle overwrite
        if output_file.exists() and not overwrite_all:
            return False, str(image_path), "File exists and overwrite disabled"
            
        # Save converted image
        Image.fromarray(rgb_image).save(str(output_file))
        
        return True, str(output_file), None
        
    except Exception as e:
        return False, str(image_path), str(e)


def update_progress_thread_safe(current, total, filename):
    """Thread-safe function to update progress in the GUI."""
    def update_gui():
        if not conversion_cancelled:
            status_label.configure(text=f"Converting {current}/{total}: {filename}")
            # Update progress bar if we add one later
            window.update_idletasks()
    
    # Schedule GUI update in main thread
    window.after(0, update_gui)


def convert_raw_images():
    """Convert selected RAW images using multithreading."""
    global output_folder_path, conversion_cancelled
    
    if not selected_files:
        messagebox.showwarning("No Files", "No files selected for conversion.")
        return

    # Use default output path if none selected
    if not output_folder_path:
        messagebox.showinfo("Output Folder", 
                          "No output folder selected. Files will be saved in the same folder as the source images.")
        output_folder_path = Path(selected_files[0]).parent

    output_format = format_var.get().lower()
    
    # Check if any output files already exist
    existing_files = []
    for img_path in selected_files:
        file_path = Path(img_path)
        output_file = Path(output_folder_path) / f"{file_path.stem}.{output_format}"
        if output_file.exists():
            existing_files.append(output_file.name)
    
    # Ask user about overwriting if files exist
    overwrite_all = True
    if existing_files:
        file_list = "\n".join(existing_files[:5])
        if len(existing_files) > 5:
            file_list += f"\n... and {len(existing_files) - 5} more files"
        
        result = messagebox.askyesnocancel("Files Already Exist", 
                                         f"The following output files already exist:\n\n{file_list}\n\nDo you want to overwrite them?")
        if result is None:  # Cancel
            return
        overwrite_all = result
    
    conversion_cancelled = False
    
    # Disable convert button during processing
    convert_button.configure(state="disabled", text="Converting...")
    cancel_button.configure(state="normal")
    
    def conversion_thread():
        """Background thread for image conversion."""
        start_time = time.time()
        converted_count = 0
        failed_count = 0
        failed_files = []
        
        try:
            # Use ThreadPoolExecutor for parallel processing
            with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
                # Submit all conversion tasks
                future_to_file = {
                    executor.submit(convert_single_image, img, output_folder_path, output_format, overwrite_all): img 
                    for img in selected_files
                }
                
                # Process completed tasks
                for i, future in enumerate(as_completed(future_to_file), 1):
                    if conversion_cancelled:
                        break
                        
                    image_path = future_to_file[future]
                    success, result_path, error = future.result()
                    
                    if success:
                        converted_count += 1
                        print(f"Converted: {result_path}")
                    else:
                        failed_count += 1
                        failed_files.append((Path(image_path).name, error))
                        if error != "File exists and overwrite disabled":
                            print(f"Failed: {result_path} - {error}")
                        else:
                            print(f"Skipped: {Path(image_path).name} - file exists")
                    
                    # Update progress
                    filename = Path(image_path).name
                    update_progress_thread_safe(i, len(selected_files), filename)
            
            # Calculate processing time
            end_time = time.time()
            processing_time = end_time - start_time
            
            # Update GUI in main thread
            def finish_conversion():
                convert_button.configure(state="normal", text="Start Conversion")
                cancel_button.configure(state="disabled")
                
                if conversion_cancelled:
                    status_label.configure(text="Conversion cancelled")
                    messagebox.showinfo("Conversion Cancelled", "Image conversion was cancelled by user.")
                else:
                    status_label.configure(text="Ready")
                    
                    # Show completion message with stats
                    skipped_count = len([f for f in failed_files if f[1] == "File exists and overwrite disabled"])
                    actual_failed_count = failed_count - skipped_count
                    
                    message = f"Conversion Complete!\n\n"
                    message += f"Successfully converted: {converted_count} images\n"
                    if skipped_count > 0:
                        message += f"Skipped (already exist): {skipped_count} images\n"
                    if actual_failed_count > 0:
                        message += f"Failed: {actual_failed_count} images\n"
                    message += f"Processing time: {processing_time:.1f} seconds\n"
                    message += f"Average time per image: {processing_time/len(selected_files):.1f} seconds"
                    
                    messagebox.showinfo("Conversion Complete", message)
                    
                    # Show failed files if any (excluding skipped files)
                    actual_failed_files = [f for f in failed_files if f[1] != "File exists and overwrite disabled"]
                    if actual_failed_files:
                        failed_list = "\n".join([f"• {name}: {error}" for name, error in actual_failed_files[:5]])
                        if len(actual_failed_files) > 5:
                            failed_list += f"\n... and {len(actual_failed_files) - 5} more files"
                        messagebox.showerror("Some Files Failed", f"Failed to convert:\n\n{failed_list}")
            
            window.after(0, finish_conversion)
            
        except Exception as e:
            def show_error():
                convert_button.configure(state="normal", text="Start Conversion")
                cancel_button.configure(state="disabled")
                status_label.configure(text="Error occurred")
                messagebox.showerror("Conversion Error", f"An error occurred during conversion: {str(e)}")
            
            window.after(0, show_error)
    
    # Start conversion in background thread
    thread = threading.Thread(target=conversion_thread, daemon=True)
    thread.start()


def cancel_conversion():
    """Cancel the ongoing conversion process."""
    global conversion_cancelled
    conversion_cancelled = True
    status_label.configure(text="Cancelling conversion...")
    cancel_button.configure(state="disabled")


def scan_folder_for_raw_files(folder_path):
    """Scan the selected folder for RAW image files."""
    global selected_files
    selected_files.clear()

    try:
        for item in os.listdir(folder_path):
            full_path = os.path.join(folder_path, item)
            if os.path.isfile(full_path):
                file_extension = Path(item).suffix.upper()
                if any(file_extension.endswith(f".{ext}") for ext in SUPPORTED_EXTENSIONS):
                    selected_files.append(Path(full_path))
        
        return selected_files
    except Exception as e:
        messagebox.showerror("Folder Error", f"Error reading folder: {str(e)}")
        return []


def select_input_folder():
    """Open dialog to select input folder containing RAW images."""
    folder_path = filedialog.askdirectory(title="Select folder containing RAW images")
    if folder_path:
        status_label.configure(text="Scanning folder for RAW files...")
        window.update()
        
        found_files = scan_folder_for_raw_files(folder_path)
        update_file_table(found_files)
        input_folder_label.configure(text=f"Input: {os.path.basename(folder_path)}")
        
        if found_files:
            status_label.configure(text=f"Found {len(found_files)} RAW files")
        else:
            status_label.configure(text="No RAW files found in selected folder")


def select_output_folder():
    """Open dialog to select output folder for converted images."""
    global output_folder_path
    folder_path = filedialog.askdirectory(title="Select output folder for converted images")
    if folder_path:
        output_folder_path = folder_path
        output_folder_label.configure(text=f"Output: {os.path.basename(folder_path)}")
        status_label.configure(text="Output folder selected")
        # Refresh table to show file existence indicators
        if selected_files:
            update_file_table(selected_files)


def update_file_table(file_paths):
    """Update the table with the list of found RAW files."""
    # Clear existing entries
    for row in file_table.get_children():
        file_table.delete(row)
    
    # Add new entries
    for path in file_paths:
        try:
            size_mb = os.path.getsize(path) / (1024 * 1024)
            
            # Check if converted file already exists
            output_format = format_var.get().lower() if format_var.get() else "jpg"
            if output_folder_path:
                output_file = Path(output_folder_path) / f"{path.stem}.{output_format}"
            else:
                output_file = path.parent / f"{path.stem}.{output_format}"
            
            # Add indicator if file already exists
            filename_display = path.name
            if output_file.exists():
                filename_display += " ⚠️"  # Warning icon for existing files
            
            file_table.insert("", tk.END, values=(filename_display, f"{size_mb:.2f} MB"))
        except OSError:
            file_table.insert("", tk.END, values=(path.name, "Error reading size"))

# Create main window
window = ctk.CTk()
window.title("Bulk RAW to JPG/PNG Converter")
window.geometry("500x500")
# window.iconbitmap("icon.ico")

# sety
# Apply default theme
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")

# Create left panel for controls
left_frame = ctk.CTkFrame(window, corner_radius=0, fg_color="transparent")
left_frame.grid(row=0, column=0, rowspan=2, sticky="nsew", padx=20, pady=0 )

# ===== INPUT FOLDER SECTION =====
input_section_label = ctk.CTkLabel(left_frame, text="INPUT FOLDER", font=ctk.CTkFont(size=14, weight="bold"))
input_section_label.grid(row=0, column=0, sticky="w", pady=(10, 5))

select_input_button = ctk.CTkButton(left_frame, text="Select Input Folder", command=select_input_folder, corner_radius=0)
select_input_button.grid(row=1, column=0, sticky="ew", pady=(0, 5))

input_folder_label = ctk.CTkLabel(left_frame, text="No folder selected")
input_folder_label.grid(row=2, column=0, sticky="w", pady=(0, 15))

# ===== OUTPUT FOLDER SECTION =====
output_section_label = ctk.CTkLabel(left_frame, text="OUTPUT FOLDER", font=ctk.CTkFont(size=14, weight="bold"))
output_section_label.grid(row=3, column=0, sticky="w", pady=(0, 5))

select_output_button = ctk.CTkButton(left_frame, text="Select Output Folder", command=select_output_folder, corner_radius=0)
select_output_button.grid(row=4, column=0, sticky="ew", pady=(0, 5))

output_folder_label = ctk.CTkLabel(left_frame, text="Same as input folder")
output_folder_label.grid(row=5, column=0, sticky="w", pady=(0, 15))

def on_format_change(*args):
    """Called when output format changes."""
    if selected_files:
        update_file_table(selected_files)


# ===== OUTPUT FORMAT SECTION =====
format_section_label = ctk.CTkLabel(left_frame, text="OUTPUT FORMAT", font=ctk.CTkFont(size=14, weight="bold"))
format_section_label.grid(row=6, column=0, sticky="w", pady=(0, 5))

format_var = tk.StringVar(value=OUTPUT_FORMATS[0])
format_var.trace_add('write', on_format_change)  # Add callback for format changes
format_combobox = ctk.CTkComboBox(left_frame, variable=format_var, values=OUTPUT_FORMATS, state="readonly", corner_radius=0)
format_combobox.grid(row=7, column=0, sticky="ew", pady=(0, 15))

# ===== CONVERSION BUTTON =====
convert_button = ctk.CTkButton(left_frame, text="Start Conversion", command=convert_raw_images, 
                              height=40, font=ctk.CTkFont(size=14, weight="bold"), corner_radius=0)
convert_button.grid(row=8, column=0, sticky="ew", pady=(10, 5))

# ===== CANCEL BUTTON =====
cancel_button = ctk.CTkButton(left_frame, text="Cancel Conversion", command=cancel_conversion, 
                             height=30, font=ctk.CTkFont(size=12), corner_radius=0, 
                             fg_color="red", hover_color="darkred", state="disabled")
cancel_button.grid(row=9, column=0, sticky="ew", pady=(0, 10))

# Add usage instructions
instructions = ctk.CTkLabel(left_frame, 
                          text="Instructions:\n1. Select input folder with RAW files\n2. (Optional) Select output folder\n3. Choose output format\n4. Click Start Conversion",
                          font=ctk.CTkFont(size=12), justify="left")
instructions.grid(row=10, column=0, sticky="ew", pady=(10, 5))

# Add performance info
perf_info = ctk.CTkLabel(left_frame, 
                        text=f"Multithreading: {MAX_WORKERS} CPU cores",
                        font=ctk.CTkFont(size=10), text_color="gray")
perf_info.grid(row=11, column=0, sticky="ew", pady=(0, 10))

# Configure left frame
left_frame.columnconfigure(0, weight=1)

# Create file table frame
table_frame = ctk.CTkFrame(window, corner_radius=0)
table_frame.grid(row=0, column=1, rowspan=2, sticky="nsew", padx=0, pady=0)

# Configure dark theme for ttk widgets
style = ttk.Style()
style.theme_use('clam')

# Configure Treeview for dark theme
style.configure("Treeview",
               background="#2b2b2b",
               foreground="#ffffff",
               fieldbackground="#2b2b2b",
               borderwidth=0,
               lightcolor="#2b2b2b",
               darkcolor="#2b2b2b",
               insertcolor="#ffffff")

style.configure("Treeview.Heading",
               background="#1a1a1a",
               foreground="#ffffff",
               borderwidth=1,
               relief="flat")

# Configure selection colors
style.map("Treeview",
         background=[('selected', '#144870')],
         foreground=[('selected', '#ffffff')])

# Configure scrollbar for dark theme
style.configure("Vertical.TScrollbar",
               background="#2b2b2b",
               troughcolor="#1a1a1a",
               bordercolor="#2b2b2b",
               arrowcolor="#ffffff",
               darkcolor="#2b2b2b",
               lightcolor="#2b2b2b")

# Create file table and scrollbar (still using ttk for better table functionality)
table_columns = ("filename", "size")
file_table = ttk.Treeview(table_frame, columns=table_columns, show="headings")
file_table.heading("filename", text="File Name")
file_table.heading("size", text="File Size")

# Configure column widths
file_table.column("filename", width=100, anchor="center")
file_table.column("size", width=50, anchor="center")

# Create scrollbar
scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=file_table.yview)
file_table.configure(yscrollcommand=scrollbar.set)

# Position table and scrollbar within the table frame
file_table.pack(side="left", fill="both", expand=True)
scrollbar.pack(side="right", fill="y")

# Add status bar at the bottom
status_frame = ctk.CTkFrame(window, corner_radius=0)
status_frame.grid(row=2, column=0, columnspan=3, sticky="ew", padx=0, pady=0)

status_label = ctk.CTkLabel(status_frame, text="Ready", anchor="w")
status_label.pack(fill="x", padx=20, pady=5)

# Configure window grid weights
window.columnconfigure(0, weight=0)  # Left panel fixed width
window.columnconfigure(1, weight=1)  # Table frame expands
window.rowconfigure(0, weight=1)     # Main content expands
window.rowconfigure(1, weight=0)     # Secondary row fixed
window.rowconfigure(2, weight=0)     # Status bar fixed

# Start the application
window.mainloop()
