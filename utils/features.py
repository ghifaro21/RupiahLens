def definition(name):
    if name.startswith("Lag_"):
        return f"Kurs {name.split('_')[1]} publikasi sebelum origin.", "IDR/USD"
    if name.startswith("MA_"):
        return f"Rata-rata kurs {name.split('_')[1]} publikasi sampai origin.", "IDR/USD"
    if name.startswith("EMA_"):
        return f"Rata-rata eksponensial kurs dengan span {name.split('_')[1]}, adjust=False.", "IDR/USD"
    if name.startswith("STD_"):
        return f"Simpangan baku sampel kurs {name.split('_')[1]} publikasi sampai origin.", "IDR/USD"
    return {
        "Current_Rate": ("Kurs yang sudah dipublikasikan pada origin.", "IDR/USD"),
        "Daily_Return": ("Kurs hari ini dibagi kurs satu publikasi lalu, dikurangi satu.", "desimal"),
        "Volatility_20": ("Simpangan baku sampel dari 20 return publikasi terakhir.", "desimal"),
        "ROC_5": ("Perubahan relatif terhadap kurs lima publikasi sebelumnya.", "desimal"),
        "RSI_14": ("100 × rata-rata gain / (rata-rata gain + loss) selama 14 perubahan. Nilai seri datar 50.", "indeks 0–100"),
        "Day_of_Week": ("Hari kalender pada origin, Senin = 0 dan Minggu = 6.", "kode hari"),
        "Month": ("Bulan kalender pada tanggal origin.", "bulan"),
        "Quarter": ("Kuartal kalender pada tanggal origin.", "kuartal"),
        "President_Era": ("Nama era dari referensi yang mencakup tanggal origin.", "kategori"),
        "Government_Term": ("Masa pemerintahan dari referensi yang mencakup origin.", "kategori"),
        "Days_In_Office": ("Selisih hari kalender sejak awal masa jabatan, dimulai dari nol.", "hari"),
        "Election_Year": ("Bernilai satu sepanjang tahun yang tercantum dalam kalender pemilu.", "flag 0/1"),
        "Transition_Period": ("Bernilai satu selama ±30 hari kalender dari pelantikan, kedua ujung termasuk.", "flag 0/1"),
        "First_100_Days": ("Bernilai satu pada hari ke-0 hingga ke-99 masa pemerintahan.", "flag 0/1"),
    }[name]
