import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import threading
from smartcard.System import readers
from smartcard.util import toHexString, toBytes
import smartcard
import os


class USIMReaderApp:
    def __init__(self, root):
        self.root = root
        self.root.title("USIM Card Reader - EFsume File")
        self.root.geometry("800x600")
        self.root.configure(bg='#f0f0f0')

        self.connection = None
        self.setup_ui()

    def setup_ui(self):
        # Main frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # Title
        title_label = ttk.Label(main_frame, text="USIM Card Reader",
                                font=("Arial", 16, "bold"))
        title_label.grid(row=0, column=0, columnspan=2, pady=10)

        # Reader selection
        ttk.Label(main_frame, text="Select Card Reader:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.reader_combo = ttk.Combobox(main_frame, width=50, state="readonly")
        self.reader_combo.grid(row=1, column=1, pady=5, padx=5)

        # Refresh button
        refresh_btn = ttk.Button(main_frame, text="Refresh Readers", command=self.refresh_readers)
        refresh_btn.grid(row=2, column=0, columnspan=2, pady=5)

        # Connect button
        self.connect_btn = ttk.Button(main_frame, text="Connect to USIM", command=self.connect_to_usim)
        self.connect_btn.grid(row=3, column=0, columnspan=2, pady=10)

        # Status label
        self.status_label = ttk.Label(main_frame, text="Status: Not connected", foreground="red")
        self.status_label.grid(row=4, column=0, columnspan=2, pady=5)

        # File content area
        ttk.Label(main_frame, text="EFsume File Content:").grid(row=5, column=0, sticky=tk.W, pady=10)

        # Text widget for file content
        self.content_text = tk.Text(main_frame, height=15, width=70, wrap=tk.WORD)
        self.content_text.grid(row=6, column=0, columnspan=2, pady=5, padx=5)

        # Scrollbar for text widget
        scrollbar = ttk.Scrollbar(main_frame, orient="vertical", command=self.content_text.yview)
        scrollbar.grid(row=6, column=2, sticky=(tk.N, tk.S))
        self.content_text.configure(yscrollcommand=scrollbar.set)

        # Buttons frame
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=7, column=0, columnspan=2, pady=10)

        # Read file button
        self.read_btn = ttk.Button(button_frame, text="Read EFsume File",
                                   command=self.read_efsume_file, state="disabled")
        self.read_btn.pack(side=tk.LEFT, padx=5)

        # Save button
        self.save_btn = ttk.Button(button_frame, text="Save to File",
                                   command=self.save_to_file, state="disabled")
        self.save_btn.pack(side=tk.LEFT, padx=5)

        # Clear button
        clear_btn = ttk.Button(button_frame, text="Clear", command=self.clear_content)
        clear_btn.pack(side=tk.LEFT, padx=5)

        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)

        # Initial reader refresh
        self.refresh_readers()

    def refresh_readers(self):
        """Refresh available card readers"""
        try:
            available_readers = readers()
            reader_names = [str(reader) for reader in available_readers]
            self.reader_combo['values'] = reader_names
            if reader_names:
                self.reader_combo.current(0)
                self.status_label.config(text="Status: Readers found", foreground="green")
            else:
                self.status_label.config(text="Status: No readers found", foreground="red")
        except Exception as e:
            self.status_label.config(text=f"Status: Error - {str(e)}", foreground="red")

    def connect_to_usim(self):
        """Connect to USIM card"""
        if not self.reader_combo.get():
            messagebox.showerror("Error", "Please select a card reader first")
            return

        def connect_thread():
            try:
                self.connect_btn.config(state="disabled")
                self.status_label.config(text="Status: Connecting...", foreground="orange")

                # Get selected reader
                reader_index = self.reader_combo.current()
                available_readers = readers()
                reader = available_readers[reader_index]

                # Connect to card
                self.connection = reader.createConnection()
                self.connection.connect()

                # Verify this is a USIM card
                if self.verify_usim_card():
                    self.root.after(0, lambda: self.on_connect_success())
                else:
                    self.root.after(0, lambda: self.on_connect_error("Not a USIM card or card not supported"))

            except Exception as e:
                self.root.after(0, lambda: self.on_connect_error(str(e)))

        # Run connection in separate thread
        threading.Thread(target=connect_thread, daemon=True).start()

    def verify_usim_card(self):
        """Verify if the card is a USIM card"""
        try:
            # Select MF (Master File)
            SELECT = [0xA0, 0xA4, 0x00, 0x00, 0x02]
            MF = [0x3F, 0x00]
            response, sw1, sw2 = self.connection.transmit(SELECT + MF)

            if sw1 == 0x90 and sw2 == 0x00:
                return True
            return False
        except:
            return False

    def on_connect_success(self):
        """Handle successful connection"""
        self.status_label.config(text="Status: Connected to USIM", foreground="green")
        self.read_btn.config(state="normal")
        self.connect_btn.config(text="Disconnect", command=self.disconnect)
        self.connect_btn.config(state="normal")

    def on_connect_error(self, error_msg):
        """Handle connection error"""
        self.status_label.config(text=f"Status: Connection failed - {error_msg}", foreground="red")
        self.connect_btn.config(state="normal")
        if self.connection:
            try:
                self.connection.disconnect()
            except:
                pass
            self.connection = None

    def disconnect(self):
        """Disconnect from USIM card"""
        try:
            if self.connection:
                self.connection.disconnect()
        except:
            pass
        finally:
            self.connection = None
            self.status_label.config(text="Status: Disconnected", foreground="red")
            self.connect_btn.config(text="Connect to USIM", command=self.connect_to_usim)
            self.read_btn.config(state="disabled")
            self.save_btn.config(state="disabled")

    def read_efsume_file(self):
        """Read EFsume file from DFtelecom"""

        def read_thread():
            try:
                self.read_btn.config(state="disabled")
                self.status_label.config(text="Status: Reading EFsume file...", foreground="orange")

                # Select DFtelecom (7F10)
                SELECT = [0xA0, 0xA4, 0x00, 0x00, 0x02]
                DFtelecom = [0x7F, 0x10]
                response, sw1, sw2 = self.connection.transmit(SELECT + DFtelecom)

                if not (sw1 == 0x90 and sw2 == 0x00):
                    raise Exception("Cannot select DFtelecom")

                # Select EFsume file (6F56)
                EFsume = [0x6F, 0x56]
                response, sw1, sw2 = self.connection.transmit(SELECT + EFsume)

                if not (sw1 == 0x90 and sw2 == 0x00):
                    raise Exception("Cannot select EFsume file")

                # Read binary data from EFsume file
                READ_BINARY = [0xA0, 0xB0, 0x00, 0x00, 0x00]
                file_content = []
                offset = 0

                while True:
                    READ_BINARY[2] = (offset >> 8) & 0xFF
                    READ_BINARY[3] = offset & 0xFF
                    READ_BINARY[4] = 0xFF  # Read maximum 256 bytes

                    response, sw1, sw2 = self.connection.transmit(READ_BINARY)

                    if sw1 == 0x90 and sw2 == 0x00:
                        file_content.extend(response)
                        offset += len(response)
                    elif sw1 == 0x6C:
                        # Wrong length, retry with correct length
                        READ_BINARY[4] = sw2
                        response, sw1, sw2 = self.connection.transmit(READ_BINARY)
                        if sw1 == 0x90 and sw2 == 0x00:
                            file_content.extend(response)
                            offset += len(response)
                        else:
                            break
                    else:
                        break

                # Convert to readable format
                hex_content = toHexString(file_content)
                ascii_content = self.bytes_to_ascii(file_content)

                result = f"Hex Content:\n{hex_content}\n\nASCII Content:\n{ascii_content}"

                self.root.after(0, lambda: self.display_content(result, file_content))

            except Exception as e:
                self.root.after(0, lambda: self.on_read_error(str(e)))

        threading.Thread(target=read_thread, daemon=True).start()

    def bytes_to_ascii(self, bytes_data):
        """Convert bytes to ASCII string, replacing non-printable characters"""
        result = []
        for byte in bytes_data:
            if 32 <= byte <= 126:  # Printable ASCII range
                result.append(chr(byte))
            else:
                result.append('.')
        return ''.join(result)

    def display_content(self, content, raw_data):
        """Display file content"""
        self.content_text.delete(1.0, tk.END)
        self.content_text.insert(1.0, content)
        self.raw_data = raw_data
        self.save_btn.config(state="normal")
        self.read_btn.config(state="normal")
        self.status_label.config(text="Status: File read successfully", foreground="green")

    def on_read_error(self, error_msg):
        """Handle read error"""
        self.status_label.config(text=f"Status: Read failed - {error_msg}", foreground="red")
        self.read_btn.config(state="normal")
        self.content_text.delete(1.0, tk.END)
        self.content_text.insert(1.0, f"Error reading file: {error_msg}")

    def save_to_file(self):
        """Save content to file"""
        try:
            filename = filedialog.asksaveasfilename(
                defaultextension=".txt",
                filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
            )
            if filename:
                with open(filename, 'w', encoding='utf-8') as f:
                    f.write(self.content_text.get(1.0, tk.END))
                messagebox.showinfo("Success", f"Content saved to {filename}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save file: {str(e)}")

    def clear_content(self):
        """Clear content text area"""
        self.content_text.delete(1.0, tk.END)
        self.save_btn.config(state="disabled")


def main():
    """Main function"""
    root = tk.Tk()
    app = USIMReaderApp(root)

    # Center window on screen
    root.update_idletasks()
    x = (root.winfo_screenwidth() - root.winfo_reqwidth()) // 2
    y = (root.winfo_screenheight() - root.winfo_reqheight()) // 2
    root.geometry(f"+{x}+{y}")

    root.mainloop()


if __name__ == "__main__":
    main()