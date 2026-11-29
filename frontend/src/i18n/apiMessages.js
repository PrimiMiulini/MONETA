/** Indonesian versions of the API's English messages. Unknown messages are shown as sent. */
import { locale } from './index'

const EXACT = {
  'A category can only belong to one bucket.': 'Satu kategori hanya boleh masuk ke satu pos.',
  'A category with this name and type already exists.': 'Kategori dengan nama dan jenis ini sudah ada.',
  'Account not found.': 'Akun tidak ditemukan.',
  'Add at least one bucket.': 'Tambahkan minimal satu pos.',
  'Amount is too large.': 'Nominal terlalu besar.',
  'An account with this email already exists.': 'Email ini sudah terdaftar.',
  'An unexpected error occurred.': 'Terjadi kesalahan yang tidak terduga.',
  'Authentication required.': 'Silakan masuk terlebih dahulu.',
  'Bucket names must be different.': 'Nama pos tidak boleh sama.',
  'Category not found.': 'Kategori tidak ditemukan.',
  'Database connection failed.': 'Gagal terhubung ke database.',
  'Enter a valid email address.': 'Masukkan alamat email yang valid.',
  'Invalid authentication token.': 'Sesi tidak valid. Silakan masuk lagi.',
  'Invalid email or password.': 'Email atau kata sandi salah.',
  'Invalid password.': 'Kata sandi tidak valid.',
  'Missing or invalid CSRF token.': 'Token keamanan tidak ada atau tidak valid. Muat ulang halaman lalu coba lagi.',
  'Must be a date in YYYY-MM-DD format.': 'Gunakan format tanggal YYYY-MM-DD.',
  'Must be a list of category IDs.': 'Harus berupa daftar ID kategori.',
  'Must be a month in YYYY-MM format.': 'Gunakan format bulan YYYY-MM.',
  'Must be a number.': 'Harus berupa angka.',
  'Must be a positive integer.': 'Harus berupa bilangan bulat positif.',
  'Must be a string.': 'Harus berupa teks.',
  'Must be a valid calendar date.': 'Tanggal tidak valid.',
  'Must be a valid month.': 'Bulan tidak valid.',
  'Must be at most 100.': 'Maksimal 100.',
  'Must be greater than zero.': 'Harus lebih dari nol.',
  'Must be on or after start_date.': 'Harus sama dengan atau setelah tanggal mulai.',
  'Must have at most 2 decimal places.': 'Maksimal 2 angka di belakang koma.',
  'Must not be negative.': 'Tidak boleh negatif.',
  'Password must contain at least one letter and one number.': 'Kata sandi harus mengandung minimal satu huruf dan satu angka.',
  'Request body must be a JSON object.': 'Format permintaan tidak valid.',
  "Savings buckets don't track spending categories.": 'Pos tabungan tidak melacak kategori pengeluaran.',
  'Send at least one field to update.': 'Ubah minimal satu kolom.',
  'Some fields are invalid.': 'Beberapa isian belum benar.',
  'This account still has transactions. Delete or move them first.':
    'Akun ini masih punya transaksi. Hapus atau pindahkan transaksinya dulu.',
  'This field is required.': 'Wajib diisi.',
  'This session has been logged out. Please log in again.': 'Sesi ini sudah keluar. Silakan masuk lagi.',
  'Transaction not found.': 'Transaksi tidak ditemukan.',
  'Year must be between 2000 and 2100.': 'Tahun harus antara 2000 dan 2100.',
  'You already have an account with this name.': 'Kamu sudah punya akun dengan nama ini.',
  "You don't have a budget plan yet.": 'Kamu belum punya rencana anggaran.',
  'Your session has expired. Please log in again.': 'Sesi kamu sudah habis. Silakan masuk lagi.',
}

const PATTERNS = [
  [/^Must be at most (\d+) characters\.$/, (n) => `Maksimal ${n} karakter.`],
  [/^Must be at most (\d+)\.$/, (n) => `Maksimal ${n}.`],
  [/^Must be one of: (.+)\.$/, (list) => `Pilih salah satu: ${list}.`],
  [/^Name must be between (\d+) and (\d+) characters\.$/, (a, b) => `Nama harus ${a} sampai ${b} karakter.`],
  [/^Password must be between (\d+) and (\d+) characters\.$/, (a, b) => `Kata sandi harus ${a} sampai ${b} karakter.`],
  [/^Percentages must add up to 100 \(now (.+)\)\.$/, (n) => `Total persentase harus 100 (sekarang ${n}).`],
  [/^Use at most (\d+) buckets\.$/, (n) => `Maksimal ${n} pos.`],
  [/^This is an (\w+) category; transaction type is (\w+)\.$/, (c, tx) =>
    `Kategori ini untuk ${c === 'income' ? 'pemasukan' : 'pengeluaran'}, sedangkan transaksinya ${tx === 'income' ? 'pemasukan' : 'pengeluaran'}.`],
]

export function translateApiMessage(message) {
  if (locale.value !== 'id' || !message) return message
  if (EXACT[message]) return EXACT[message]
  for (const [pattern, build] of PATTERNS) {
    const match = message.match(pattern)
    if (match) return build(...match.slice(1))
  }
  return message
}
