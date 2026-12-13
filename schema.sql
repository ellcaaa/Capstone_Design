-- Skema basis data PANDU (Pantau Data Utilitas), SQLite
-- Tanggal disimpan sebagai teks YYYY-MM-DD, periode sebagai teks YYYY-MM.
PRAGMA foreign_keys = ON;

CREATE TABLE unit (
    kode_unit  TEXT PRIMARY KEY CHECK (kode_unit GLOB '[HRP][0-9][0-9]'),
    nama_unit  TEXT NOT NULL,
    kelompok   TEXT NOT NULL CHECK (kelompok IN ('Hotel', 'Resort', 'Properti'))
);

CREATE TABLE parameter (
    id_parameter   INTEGER PRIMARY KEY,
    nama_parameter TEXT NOT NULL UNIQUE,
    indikator      TEXT NOT NULL CHECK (indikator IN ('Listrik', 'Air Bersih', 'Air Limbah')),
    satuan         TEXT NOT NULL CHECK (satuan IN ('kWh', 'm3'))
);

CREATE TABLE keberlakuan (
    kode_unit    TEXT    NOT NULL REFERENCES unit (kode_unit),
    id_parameter INTEGER NOT NULL REFERENCES parameter (id_parameter),
    berlaku      INTEGER NOT NULL CHECK (berlaku IN (0, 1)),
    PRIMARY KEY (kode_unit, id_parameter)
);

CREATE TABLE isian (
    id_isian     INTEGER PRIMARY KEY AUTOINCREMENT,
    kode_unit    TEXT    NOT NULL,
    id_parameter INTEGER NOT NULL,
    periode      TEXT    NOT NULL CHECK (periode GLOB '[0-9][0-9][0-9][0-9]-[0-1][0-9]'),
    nilai        REAL    NOT NULL CHECK (nilai >= 0),
    tanggal_isi  TEXT    NOT NULL CHECK (tanggal_isi  GLOB '[0-9][0-9][0-9][0-9]-[0-1][0-9]-[0-3][0-9]'),
    tanggal_ubah TEXT    NOT NULL CHECK (tanggal_ubah GLOB '[0-9][0-9][0-9][0-9]-[0-1][0-9]-[0-3][0-9]'),
    UNIQUE (kode_unit, id_parameter, periode),
    FOREIGN KEY (kode_unit, id_parameter) REFERENCES keberlakuan (kode_unit, id_parameter)
);

-- Isian hanya boleh dibuat untuk parameter yang berlaku pada unit tersebut.
CREATE TRIGGER trg_isian_berlaku
BEFORE INSERT ON isian
WHEN (SELECT berlaku FROM keberlakuan
      WHERE kode_unit = NEW.kode_unit AND id_parameter = NEW.id_parameter) = 0
BEGIN
    SELECT RAISE(ABORT, 'Parameter tidak berlaku untuk unit ini');
END;

CREATE TABLE penanda (
    id_penanda     INTEGER PRIMARY KEY AUTOINCREMENT,
    id_isian       INTEGER NOT NULL REFERENCES isian (id_isian),
    jenis          TEXT    NOT NULL CHECK (jenis IN ('Nol', 'Lebih dari 3 kali', 'Kurang dari sepertiga')),
    nilai_awal     REAL    NOT NULL CHECK (nilai_awal >= 0),
    status         TEXT    NOT NULL DEFAULT 'Terbuka' CHECK (status IN ('Terbuka', 'Dikoreksi', 'Diterima')),
    nilai_koreksi  REAL    CHECK (nilai_koreksi IS NULL OR nilai_koreksi >= 0),
    tanggal_tinjau TEXT    CHECK (tanggal_tinjau IS NULL
                                  OR tanggal_tinjau GLOB '[0-9][0-9][0-9][0-9]-[0-1][0-9]-[0-3][0-9]'),
    UNIQUE (id_isian, jenis),
    CHECK ((status = 'Terbuka' AND tanggal_tinjau IS NULL)
        OR (status <> 'Terbuka' AND tanggal_tinjau IS NOT NULL)),
    CHECK ((status = 'Dikoreksi' AND nilai_koreksi IS NOT NULL)
        OR (status <> 'Dikoreksi' AND nilai_koreksi IS NULL))
);

CREATE TABLE pengingat (
    id_pengingat    INTEGER PRIMARY KEY AUTOINCREMENT,
    kode_unit       TEXT NOT NULL REFERENCES unit (kode_unit),
    periode         TEXT NOT NULL CHECK (periode GLOB '[0-9][0-9][0-9][0-9]-[0-1][0-9]'),
    tahap           TEXT NOT NULL CHECK (tahap IN ('Akhir Bulan', 'Tanggal 3', 'Tanggal 5', 'Harian')),
    tanggal         TEXT NOT NULL CHECK (tanggal GLOB '[0-9][0-9][0-9][0-9]-[0-1][0-9]-[0-3][0-9]'),
    parameter_belum TEXT NOT NULL,
    saluran         TEXT NOT NULL CHECK (saluran IN ('Aplikasi', 'Email')),
    status_kirim    TEXT NOT NULL CHECK (status_kirim IN ('Terkirim', 'Gagal')),
    UNIQUE (kode_unit, periode, tahap, tanggal, saluran)
);

CREATE TABLE pengguna (
    id_pengguna   INTEGER PRIMARY KEY AUTOINCREMENT,
    nama_pengguna TEXT NOT NULL UNIQUE,
    kata_sandi    TEXT NOT NULL,          -- hash, bukan teks asli
    peran         TEXT NOT NULL CHECK (peran IN ('Unit', 'Sustainability', 'Manajemen')),
    kode_unit     TEXT REFERENCES unit (kode_unit),
    email         TEXT,
    CHECK ((peran = 'Unit' AND kode_unit IS NOT NULL)
        OR (peran <> 'Unit' AND kode_unit IS NULL))
);

CREATE INDEX idx_isian_periode   ON isian (periode);
CREATE INDEX idx_isian_unit      ON isian (kode_unit, periode);
CREATE INDEX idx_penanda_status  ON penanda (status);
CREATE INDEX idx_pengingat_unit  ON pengingat (kode_unit, periode);

-- Total per unit, periode, dan indikator. Air Bersih = Air Tanah + PDAM (dihitung, tidak disimpan).
-- jumlah_terisi dibandingkan dengan jumlah parameter berlaku untuk menentukan kelengkapan.
CREATE VIEW v_total_indikator AS
SELECT i.kode_unit, i.periode, p.indikator,
       SUM(i.nilai) AS total,
       COUNT(*)     AS jumlah_terisi
FROM isian i
JOIN parameter p ON p.id_parameter = i.id_parameter
GROUP BY i.kode_unit, i.periode, p.indikator;
