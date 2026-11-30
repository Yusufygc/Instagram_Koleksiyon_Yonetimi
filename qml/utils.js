.pragma library

// Aramada büyük/küçük harf ve Türkçe İ/ı farkını yok sayar.
function fold(value) {
    return String(value).replace(/İ/g, "i").toLowerCase().replace(/ı/g, "i")
}
