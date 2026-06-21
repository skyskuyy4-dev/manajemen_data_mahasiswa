import re
import time
import json
import sqlite3
from flask import Flask, render_template, request, jsonify, redirect, url_for, session

app = Flask(__name__)
app.secret_key = "kunci_rahasia_manajemen_mahasiswa"

# =========================================================================
# 1. KONSEP OOP
# =========================================================================

class Orang:
    def __init__(self, nama):
        self._nama = nama

    @property
    def nama(self):
        return self._nama

class Mahasiswa(Orang):
    def __init__(self, nim, nama, prodi, ipk, status="Aktif"):
        super().__init__(nama)
        self.__nim = nim
        self.__prodi = prodi
        self.__ipk = float(ipk)
        self.__status = status

    @property
    def nim(self): return self.__nim
    @property
    def prodi(self): return self.__prodi
    @property
    def ipk(self): return self.__ipk
    @property
    def status(self): return self.__status

    def to_dict(self):
        return {
            "nim": self.__nim,
            "nama": self._nama,
            "prodi": self.__prodi,
            "ipk": self.__ipk,
            "status": self.__status
        }

    @staticmethod
    def from_dict(data):
        return Mahasiswa(data['nim'], data['nama'], data['prodi'], data['ipk'], data['status'])


# =========================================================================
# 2. FILE I/O
# =========================================================================

class DataManager:
    def __init__(self, filename="data_mahasiswa.json"):
        self.filename = filename
    
    def save_to_file(self, daftar_mahasiswa):
        try:
            data = [mhs.to_dict() for mhs in daftar_mahasiswa]
            with open(self.filename, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
            return True, f"Data berhasil disimpan ke {self.filename}"
        except Exception as e:
            return False, f"Gagal menyimpan: {str(e)}"
    
    def load_from_file(self):
        try:
            with open(self.filename, 'r', encoding='utf-8') as f:
                data = json.load(f)
            return [Mahasiswa.from_dict(item) for item in data]
        except FileNotFoundError:
            return []
        except Exception as e:
            return []


# =========================================================================
# 3. ALGORITMA SORTING
# =========================================================================

class SortingAlgorithms:
    @staticmethod
    def bubble_sort(arr, key='ipk', ascending=False):
        n = len(arr)
        for i in range(n):
            for j in range(0, n-i-1):
                val1 = getattr(arr[j], key)
                val2 = getattr(arr[j+1], key)
                if ascending:
                    if val1 > val2:
                        arr[j], arr[j+1] = arr[j+1], arr[j]
                else:
                    if val1 < val2:
                        arr[j], arr[j+1] = arr[j+1], arr[j]
        return arr
    
    @staticmethod
    def merge_sort(arr, key='nim'):
        if len(arr) <= 1:
            return arr
        mid = len(arr) // 2
        left = SortingAlgorithms.merge_sort(arr[:mid], key)
        right = SortingAlgorithms.merge_sort(arr[mid:], key)
        result = []
        i = j = 0
        while i < len(left) and j < len(right):
            if getattr(left[i], key) < getattr(right[j], key):
                result.append(left[i])
                i += 1
            else:
                result.append(right[j])
                j += 1
        result.extend(left[i:])
        result.extend(right[j:])
        return result

    @staticmethod
    def insertion_sort(arr, key='ipk', ascending=False):
        for i in range(1, len(arr)):
            current = arr[i]
            j = i - 1
            while j >= 0 and (
                (getattr(arr[j], key) > getattr(current, key)) if ascending 
                else (getattr(arr[j], key) < getattr(current, key))
            ):
                arr[j + 1] = arr[j]
                j -= 1
            arr[j + 1] = current
        return arr
    
    @staticmethod
    def selection_sort(arr, key='ipk', ascending=False):
        n = len(arr)
        for i in range(n):
            idx = i
            for j in range(i + 1, n):
                if ascending:
                    if getattr(arr[j], key) < getattr(arr[idx], key):
                        idx = j
                else:
                    if getattr(arr[j], key) > getattr(arr[idx], key):
                        idx = j
            arr[i], arr[idx] = arr[idx], arr[i]
        return arr


# =========================================================================
# 4. ALGORITMA SEARCHING
# =========================================================================

class SearchingAlgorithms:
    @staticmethod
    def linear_search(arr, keyword):
        hasil = []
        keyword_lower = keyword.lower()
        for mhs in arr:
            if keyword_lower in mhs.nama.lower() or keyword_lower in mhs.nim:
                hasil.append(mhs)
        return hasil
    
    @staticmethod
    def binary_search(arr, target_nim):
        sorted_arr = SortingAlgorithms.merge_sort(arr.copy(), 'nim')
        low, high = 0, len(sorted_arr) - 1
        while low <= high:
            mid = (low + high) // 2
            if sorted_arr[mid].nim == target_nim:
                return [sorted_arr[mid]]
            elif sorted_arr[mid].nim < target_nim:
                low = mid + 1
            else:
                high = mid - 1
        return []


# =========================================================================
# 5. DATABASE
# =========================================================================

def get_db_connection():
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                username TEXT PRIMARY KEY,
                password TEXT NOT NULL
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS mahasiswa (
                nim TEXT PRIMARY KEY,
                nama TEXT NOT NULL,
                prodi TEXT NOT NULL,
                ipk REAL NOT NULL,
                status TEXT NOT NULL
            )
        ''')
        cursor.execute("INSERT OR IGNORE INTO users (username, password) VALUES (?, ?)", ("admin", "12345"))
        conn.commit()
        conn.close()
        print("✅ Database berhasil diinisialisasi!")
    except Exception as e:
        print(f"❌ Error init_db: {e}")

def fetch_all_mahasiswa():
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM mahasiswa")
        rows = cursor.fetchall()
        conn.close()
        daftar = []
        for row in rows:
            daftar.append(Mahasiswa(row['nim'], row['nama'], row['prodi'], row['ipk'], row['status']))
        return daftar
    except Exception as e:
        return []


# =========================================================================
# 6. VALIDASI REGEX
# =========================================================================

class Validator:
    @staticmethod
    def validate_nim(nim):
        return re.match(r"^\d{10,12}$", nim) is not None
    
    @staticmethod
    def validate_nama(nama):
        return re.match(r"^[a-zA-Z\s\.]{3,50}$", nama) is not None
    
    @staticmethod
    def validate_ipk(ipk):
        return re.match(r"^(0(\.\d{1,2})?|[1-3](\.\d{1,2})?|4(\.0{1,2})?)$", str(ipk)) is not None
    
    @staticmethod
    def get_validation_errors(nim, nama, ipk):
        errors = []
        if not Validator.validate_nim(nim):
            errors.append("NIM harus 10-12 digit angka!")
        if not Validator.validate_nama(nama):
            errors.append("Nama minimal 3 huruf, maksimal 50 huruf!")
        if not Validator.validate_ipk(ipk):
            errors.append("IPK harus antara 0.00 - 4.00!")
        return errors


# =========================================================================
# 7. ROUTING HALAMAN
# =========================================================================

@app.route('/')
def index():
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        try:
            conn = get_db_connection()
            user = conn.execute("SELECT * FROM users WHERE username = ? AND password = ?", (username, password)).fetchone()
            conn.close()
            if user:
                session['user'] = username
                return redirect(url_for('dashboard'))
            else:
                return render_template('login.html', error="Username atau Password salah!")
        except Exception as e:
            return render_template('login.html', error=f"Error: {str(e)}")
    return render_template('login.html')

@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect(url_for('login'))
    return render_template('dashboard.html', username=session['user'])

@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect(url_for('login'))


# =========================================================================
# 8. API ENDPOINTS
# =========================================================================

@app.route('/api/mahasiswa', methods=['GET'])
def api_get_mahasiswa():
    try:
        start_time = time.time()
        data = fetch_all_mahasiswa()
        search_type = request.args.get('search_type')
        keyword = request.args.get('keyword')
        sort_by = request.args.get('sort_by')
        sort_order = request.args.get('sort_order', 'asc')
        complexity_info = "O(1) - Data from database"
        if keyword:
            if search_type == "nim":
                data = SearchingAlgorithms.binary_search(data, keyword)
                complexity_info = "O(log n) - Binary Search"
            else:
                data = SearchingAlgorithms.linear_search(data, keyword)
                complexity_info = "O(n) - Linear Search"
        if sort_by == "ipk":
            ascending = sort_order == 'asc'
            data = SortingAlgorithms.bubble_sort(data.copy(), 'ipk', ascending)
            complexity_info += " + O(n²) - Bubble Sort"
        elif sort_by == "nim":
            data = SortingAlgorithms.merge_sort(data.copy(), 'nim')
            complexity_info += " + O(n log n) - Merge Sort"
        total = len(data)
        aktif = sum(1 for m in data if m.status.lower() == "aktif")
        avg_ipk = sum(m.ipk for m in data) / total if total > 0 else 0
        max_ipk = max([m.ipk for m in data], default=0)
        execution_time = (time.time() - start_time) * 1000
        return jsonify({
            "data": [m.to_dict() for m in data],
            "stats": {"total": total, "aktif": aktif, "avg_ipk": round(avg_ipk, 2), "max_ipk": round(max_ipk, 2)},
            "complexity": complexity_info,
            "time_ms": round(execution_time, 4)
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/mahasiswa/tambah', methods=['POST'])
def api_tambah_mahasiswa():
    try:
        data = request.json
        nim = data.get('nim', '').strip()
        nama = data.get('nama', '').strip()
        prodi = data.get('prodi', '').strip()
        ipk = data.get('ipk', '').strip()
        status = data.get('status', 'Aktif')
        errors = Validator.get_validation_errors(nim, nama, ipk)
        if errors:
            return jsonify({"status": "error", "message": " | ".join(errors)}), 400
        conn = get_db_connection()
        conn.execute("INSERT INTO mahasiswa (nim, nama, prodi, ipk, status) VALUES (?, ?, ?, ?, ?)",
                     (nim, nama, prodi, float(ipk), status))
        conn.commit()
        conn.close()
        return jsonify({"status": "success", "message": "Data berhasil ditambahkan!"})
    except sqlite3.IntegrityError:
        return jsonify({"status": "error", "message": "NIM sudah terdaftar!"}), 400
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/mahasiswa/edit/<nim>', methods=['PUT'])
def api_edit_mahasiswa(nim):
    try:
        data = request.json
        nama = data.get('nama', '').strip()
        prodi = data.get('prodi', '').strip()
        ipk = data.get('ipk', '').strip()
        status = data.get('status', 'Aktif')
        errors = Validator.get_validation_errors(nim, nama, ipk)
        if errors:
            return jsonify({"status": "error", "message": " | ".join(errors)}), 400
        conn = get_db_connection()
        conn.execute("UPDATE mahasiswa SET nama=?, prodi=?, ipk=?, status=? WHERE nim=?",
                     (nama, prodi, float(ipk), status, nim))
        conn.commit()
        conn.close()
        return jsonify({"status": "success", "message": "Data berhasil diupdate!"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/mahasiswa/hapus/<nim>', methods=['DELETE'])
def api_hapus_mahasiswa(nim):
    try:
        conn = get_db_connection()
        conn.execute("DELETE FROM mahasiswa WHERE nim = ?", (nim,))
        conn.commit()
        conn.close()
        return jsonify({"status": "success", "message": "Data berhasil dihapus!"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/mahasiswa/generate', methods=['POST'])
def api_generate():
    try:
        sample = [
            ("2010114001", "Muhammad Fitra", "Teknik Informatika", 3.85, "Aktif"),
            ("2010114005", "Siti Aminah", "Sistem Informasi", 3.40, "Aktif"),
            ("2010114002", "Andi Wijaya", "Teknik Informatika", 2.90, "Cuti"),
            ("2010114012", "Riska Amelia", "Manajemen", 4.00, "Aktif"),
            ("2010114009", "Budi Santoso", "Akuntansi", 3.15, "Pasif"),
            ("2010114015", "Dewi Lestari", "Psikologi", 3.75, "Aktif"),
            ("2010114020", "Eko Prasetyo", "Hukum", 3.20, "Aktif"),
        ]
        conn = get_db_connection()
        for s in sample:
            conn.execute("INSERT OR IGNORE INTO mahasiswa (nim, nama, prodi, ipk, status) VALUES (?, ?, ?, ?, ?)", s)
        conn.commit()
        conn.close()
        return jsonify({"status": "success", "message": f"{len(sample)} data contoh berhasil ditambahkan!"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/mahasiswa/file/save', methods=['POST'])
def api_save_file():
    try:
        data = fetch_all_mahasiswa()
        manager = DataManager()
        success, message = manager.save_to_file(data)
        return jsonify({"status": "success" if success else "error", "message": message})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/mahasiswa/file/load', methods=['POST'])
def api_load_file():
    try:
        manager = DataManager()
        data = manager.load_from_file()
        if not data:
            return jsonify({"status": "error", "message": "Tidak ada data di file!"}), 400
        conn = get_db_connection()
        for mhs in data:
            conn.execute("INSERT OR REPLACE INTO mahasiswa (nim, nama, prodi, ipk, status) VALUES (?, ?, ?, ?, ?)",
                         (mhs.nim, mhs.nama, mhs.prodi, mhs.ipk, mhs.status))
        conn.commit()
        conn.close()
        return jsonify({"status": "success", "message": f"{len(data)} data berhasil dimuat dari file!"})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/mahasiswa/sort', methods=['GET'])
def api_sort_mahasiswa():
    try:
        data = fetch_all_mahasiswa()
        field = request.args.get('field', 'ipk')
        order = request.args.get('order', 'desc')
        algorithm = request.args.get('algorithm', 'bubble')
        
        start_time = time.time()
        
        if algorithm == 'bubble':
            data = SortingAlgorithms.bubble_sort(data.copy(), field, order == 'asc')
            algo_name = 'Bubble Sort'
            complexity = 'O(n²)'
        elif algorithm == 'merge':
            data = SortingAlgorithms.merge_sort(data.copy(), field)
            algo_name = 'Merge Sort'
            complexity = 'O(n log n)'
        elif algorithm == 'insertion':
            data = SortingAlgorithms.insertion_sort(data.copy(), field, order == 'asc')
            algo_name = 'Insertion Sort'
            complexity = 'O(n²)'
        elif algorithm == 'selection':
            data = SortingAlgorithms.selection_sort(data.copy(), field, order == 'asc')
            algo_name = 'Selection Sort'
            complexity = 'O(n²)'
        else:
            data = SortingAlgorithms.bubble_sort(data.copy(), field, order == 'asc')
            algo_name = 'Bubble Sort'
            complexity = 'O(n²)'
        
        execution_time = (time.time() - start_time) * 1000
        
        return jsonify({
            "status": "success",
            "data": [m.to_dict() for m in data],
            "algorithm": algo_name,
            "complexity": complexity,
            "time_ms": round(execution_time, 4),
            "count": len(data)
        })
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


# =========================================================================
# 9. REGISTER
# =========================================================================

@app.route('/api/register', methods=['POST'])
def api_register():
    try:
        data = request.get_json()
        if not data:
            return jsonify({"status": "error", "message": "Data tidak valid!"}), 400
        username = data.get('username', '').strip()
        password = data.get('password', '').strip()
        if not username or not password:
            return jsonify({"status": "error", "message": "Username dan password harus diisi!"}), 400
        if len(username) < 3:
            return jsonify({"status": "error", "message": "Username minimal 3 karakter!"}), 400
        if len(password) < 3:
            return jsonify({"status": "error", "message": "Password minimal 3 karakter!"}), 400
        conn = get_db_connection()
        existing = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        if existing:
            conn.close()
            return jsonify({"status": "error", "message": "Username sudah terdaftar!"}), 400
        conn.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, password))
        conn.commit()
        conn.close()
        return jsonify({"status": "success", "message": "Registrasi berhasil! Silakan login."})
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500


# =========================================================================
# 10. JALANKAN SERVER
# =========================================================================

if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=5000, debug=True)