import customtkinter as ctk
from tkinter import filedialog, messagebox
import pypandoc
import threading
import os
import fitz  # PyMuPDF: PDF'ten veri ayıklamak için

# Görsel Ayarlar
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class App(ctk.CTk):
    def __init__(self):
        super().__init__()

        # Pencere Yapılandırması
        self.title("Pro PDF to EPUB")
        self.geometry("700x450")

        # Veri Saklama Alanları (Değişkenler)
        self.input_path = ""
        self.output_folder = ""

        self.setup_ui()

    def setup_ui(self):
        """Arayüz elemanlarını yerleştirir."""
        self.grid_columnconfigure(0, weight=1)

        # 1. Başlık
        self.lbl_header = ctk.CTkLabel(self, text="PDF -> EPUB Dönüştürücü", font=("Arial", 26, "bold"))
        self.lbl_header.grid(row=0, column=0, pady=30)

        # 2. Giriş Dosyası Bölümü
        self.in_frame = ctk.CTkFrame(self)
        self.in_frame.grid(row=1, column=0, padx=20, pady=10, sticky="ew")
        
        self.btn_in = ctk.CTkButton(self.in_frame, text="PDF Seç", command=self.select_input)
        self.btn_in.pack(side="left", padx=10, pady=10)
        
        self.lbl_in = ctk.CTkLabel(self.in_frame, text="Lütfen bir dosya seçin...", text_color="gray")
        self.lbl_in.pack(side="left", padx=10)

        # 3. Çıkış Klasörü Bölümü
        self.out_frame = ctk.CTkFrame(self)
        self.out_frame.grid(row=2, column=0, padx=20, pady=10, sticky="ew")
        
        self.btn_out = ctk.CTkButton(self.out_frame, text="Klasör Seç", command=self.select_output)
        self.btn_out.pack(side="left", padx=10, pady=10)
        
        self.lbl_out = ctk.CTkLabel(self.out_frame, text="Kayıt yeri varsayılan olarak kaynak klasördür.", text_color="gray")
        self.lbl_out.pack(side="left", padx=10)

        # 4. İşlem Butonu ve Durum
        self.btn_convert = ctk.CTkButton(self, text="Dönüştürmeyi Başlat", 
                                          command=self.start_thread, 
                                          state="disabled", height=40, font=("Arial", 14, "bold"))
        self.btn_convert.grid(row=3, column=0, pady=30)

        self.progress = ctk.CTkProgressBar(self, mode="indeterminate", width=400)
        
    def select_input(self):
        path = filedialog.askopenfilename(filetypes=[("PDF Dosyası", "*.pdf")])
        if path:
            self.input_path = path
            self.lbl_in.configure(text=os.path.basename(path), text_color="white")
            self.btn_convert.configure(state="normal")

    def select_output(self):
        folder = filedialog.askdirectory()
        if folder:
            self.output_folder = folder
            self.lbl_out.configure(text=folder, text_color="white")

    def start_thread(self):
        """Threading kullanarak arayüzün donmasını engeller."""
        self.btn_convert.configure(state="disabled")
        self.progress.grid(row=4, column=0, pady=10)
        self.progress.start()
        
        # İşlemi arka planda başlat
        threading.Thread(target=self.convert_process, daemon=True).start()

    def convert_process(self):
        """Asıl dönüşüm mantığı: PDF -> HTML -> EPUB."""
        temp_html = "temp_content.html"
        try:
            # 1. PDF'i aç ve HTML olarak dışarı çıkar
            doc = fitz.open(self.input_path)
            html_content = ""
            for page in doc:
                html_content += page.get_text("html")
            doc.close()

            # Geçici bir HTML dosyası oluştur
            with open(temp_html, "w", encoding="utf-8") as f:
                f.write(html_content)

            # 2. Dosya adını ve yolunu belirleme
            base_name = os.path.splitext(os.path.basename(self.input_path))[0]
            if not self.output_folder:
                self.output_folder = os.path.dirname(self.input_path)
            
            save_path = os.path.join(self.output_folder, f"{base_name}.epub")
            
            # 3. Pandoc ile HTML'den EPUB'a dönüştür (Artık hata vermeyecek!)
            pypandoc.convert_file(temp_html, 'epub', outputfile=save_path)
            
            # Geçici dosyayı sil
            if os.path.exists(temp_html):
                os.remove(temp_html)
            
            # Başarılı biterse UI'ı güncelle
            self.after(0, lambda: self.show_result(True, save_path))
            
        except Exception as e:
            if os.path.exists(temp_html):
                os.remove(temp_html)
            error_msg = str(e)
            self.after(0, lambda: self.show_result(False, error_msg))

    def show_result(self, success, msg):
        self.progress.stop()
        self.progress.grid_forget()
        self.btn_convert.configure(state="normal")
        
        if success:
            messagebox.showinfo("Başarılı", f"Dosya hazır:\n{msg}")
        else:
            messagebox.showerror("Hata", f"Bir şeyler yanlış gitti:\n{msg}")

if __name__ == "__main__":
    app = App()
    app.mainloop()