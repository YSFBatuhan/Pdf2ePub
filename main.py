import customtkinter as ctk
from tkinter import filedialog, messagebox
import pypandoc
import threading
import os
import fitz  # PyMuPDF: PDF işlemleri için kullanılan ana kütüphane
import shutil
import re
from pathlib import Path

# --- GÖRSEL AYARLAR ---
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class App(ctk.CTk):
    """
    Uygulama Sınıfı: PDF'ten EPUB'a profesyonel dönüşüm sağlar.
    """
    def __init__(self):
        super().__init__()

        self.title("Pro PDF to EPUB v6 - Kitap Formatı")
        self.geometry("750x550")

        self.input_path = ""
        self.output_folder = ""
        self.last_output_epub = ""
        
        self.setup_ui()

    def setup_ui(self):
        self.grid_columnconfigure(0, weight=1)

        self.lbl_header = ctk.CTkLabel(self, text="Akıllı PDF -> EPUB Dönüştürücü", font=("Arial", 26, "bold"))
        self.lbl_header.grid(row=0, column=0, pady=25)

        # PDF Seçme
        self.in_frame = ctk.CTkFrame(self)
        self.in_frame.grid(row=1, column=0, padx=20, pady=10, sticky="ew")
        self.btn_in = ctk.CTkButton(self.in_frame, text="PDF Seç", command=self.select_input)
        self.btn_in.pack(side="left", padx=10, pady=10)
        self.lbl_in = ctk.CTkLabel(self.in_frame, text="Lütfen bir dosya seçin...", text_color="gray")
        self.lbl_in.pack(side="left", padx=10)

        # Klasör Seçme
        self.out_frame = ctk.CTkFrame(self)
        self.out_frame.grid(row=2, column=0, padx=20, pady=10, sticky="ew")
        self.btn_out = ctk.CTkButton(self.out_frame, text="Klasör Seç", command=self.select_output)
        self.btn_out.pack(side="left", padx=10, pady=10)
        self.lbl_out = ctk.CTkLabel(self.out_frame, text="Varsayılan: PDF Klasörü", text_color="gray")
        self.lbl_out.pack(side="left", padx=10)

        # Bilgi Notu
        self.lbl_info = ctk.CTkLabel(self, text="Türkçe 'ı' harfi ve akışkan metin iyileştirmeleri aktif.", font=("Arial", 12), text_color="cyan")
        self.lbl_info.grid(row=3, column=0, pady=5)

        self.btn_convert = ctk.CTkButton(self, text="Dönüştürmeyi Başlat", 
                                          command=self.start_thread, 
                                          state="disabled", height=45, font=("Arial", 16, "bold"))
        self.btn_convert.grid(row=4, column=0, pady=20)

        self.btn_open_folder = ctk.CTkButton(self, text="📁 Dosyayı Klasörde Göster", 
                                              command=self.open_output_folder,
                                              fg_color="transparent", border_width=2, text_color="white")

        self.progress = ctk.CTkProgressBar(self, mode="indeterminate", width=500)
        
    def select_input(self):
        path = filedialog.askopenfilename(filetypes=[("PDF Dosyaları", "*.pdf")])
        if path:
            self.input_path = path
            self.lbl_in.configure(text=os.path.basename(path), text_color="white")
            self.btn_convert.configure(state="normal")

    def select_output(self):
        folder = filedialog.askdirectory()
        if folder:
            self.output_folder = folder
            self.lbl_out.configure(text=folder, text_color="white")

    def open_output_folder(self):
        if self.last_output_epub and os.path.exists(self.last_output_epub):
            folder = os.path.dirname(self.last_output_epub)
            os.startfile(folder)

    def start_thread(self):
        self.btn_convert.configure(state="disabled")
        self.btn_open_folder.grid_forget()
        self.progress.grid(row=5, column=0, pady=10)
        self.progress.start()
        threading.Thread(target=self.convert_process, daemon=True).start()

    def clean_text(self, text):
        """Metindeki gereksiz boşlukları ve kırık satırları temizler."""
        if not text: return ""
        # Unicode temizliği (Türkçe karakterleri korur)
        text = text.encode("utf-8", "ignore").decode("utf-8")
        # Satır sonu birleştirmesi (Eğer satır küçük harfle veya virgülle bitiyorsa sonrakiyle birleştir)
        text = re.sub(r'([a-zçğıöşuü,])\n([a-zçğıöşuü])', r'\1 \2', text)
        # Birden fazla boşluğu teke indir
        text = re.sub(r' +', ' ', text)
        return text.strip()

    def convert_process(self):
        base_path = Path(self.input_path).parent
        if self.output_folder:
            base_path = Path(self.output_folder)
            
        temp_dir = base_path / "epub_temp_work"
        img_dir = temp_dir / "images"
        
        if temp_dir.exists(): shutil.rmtree(temp_dir)
        temp_dir.mkdir(parents=True, exist_ok=True)
        img_dir.mkdir(exist_ok=True)

        try:
            doc = fitz.open(self.input_path)
            base_filename = Path(self.input_path).stem
            
            # YAML Meta Verisi (Dil ve Karakter Desteği)
            md_content = f"---\ntitle: {base_filename}\nlang: tr-TR\n---\n\n"
            
            processed_images = set()
            full_text_accumulator = ""

            for page_num in range(len(doc)):
                page = doc[page_num]
                
                # 1. Resimleri Ayıkla ve Filtrele
                images = page.get_images(full=True)
                for img_index, img in enumerate(images):
                    xref = img[0]
                    if xref in processed_images: continue
                    
                    base_image = doc.extract_image(xref)
                    w, h = base_image["width"], base_image["height"]
                    
                    # Sayfa süslerini elemek için boyut filtresi
                    if w < 120 or h < 120 or (w * h) < 25000: continue
                        
                    img_name = f"img_{xref}.{base_image['ext']}"
                    with open(img_dir / img_name, "wb") as f:
                        f.write(base_image["image"])
                    
                    # Resim ekle (Alt metinsiz)
                    full_text_accumulator += f"\n\n![](images/{img_name})\n\n"
                    processed_images.add(xref)

                # 2. Metni Ayıkla ve Birleştir
                blocks = page.get_text("blocks")
                for b in blocks:
                    block_text = b[4].strip()
                    # Sayfa numarası gibi çok kısa sayısal öğeleri atla
                    if len(block_text) < 4 and block_text.isdigit(): continue
                    
                    # Blok metnini temizle ve ekle
                    cleaned = self.clean_text(block_text)
                    if cleaned:
                        full_text_accumulator += f"{cleaned}\n\n"

            doc.close()

            # Markdown dosyasını kaydet
            temp_md = temp_dir / "content.md"
            with open(temp_md, "w", encoding="utf-8") as f:
                f.write(full_text_accumulator)

            # 3. Pandoc ile EPUB'a Dönüştür
            output_epub = base_path / (base_filename + "_kitap.epub")
            
            pypandoc.convert_file(
                str(temp_md), 
                'epub', 
                outputfile=str(output_epub),
                extra_args=[
                    '--resource-path', str(temp_dir),
                    '--epub-chapter-level=1',
                    '--metadata', f'title={base_filename}'
                ]
            )

            shutil.rmtree(temp_dir)
            self.last_output_epub = str(output_epub)
            self.after(0, lambda: self.show_result(True, str(output_epub)))
            
        except Exception as e:
            if temp_dir.exists(): shutil.rmtree(temp_dir)
            err_msg = str(e)
            self.after(0, lambda: self.show_result(False, err_msg))

    def show_result(self, success, msg):
        self.progress.stop()
        self.progress.grid_forget()
        self.btn_convert.configure(state="normal")
        if success:
            self.btn_open_folder.grid(row=6, column=0, pady=10)
            messagebox.showinfo("Başarılı", f"EPUB Kitap Formatında Hazır!\n\nTürkçe karakterler ve sayfa akışı düzenlendi.")
        else:
            messagebox.showerror("Hata", f"Dönüştürme başarısız:\n{msg}")

if __name__ == "__main__":
    app = App()
    app.mainloop()