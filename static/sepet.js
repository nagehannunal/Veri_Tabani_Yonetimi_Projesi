function sepeteEkle(buton) {

    let adet = buton.parentElement.querySelector(".adet");

    if (Number(adet.value) < 99) {
        adet.value = Number(adet.value) + 1;
    }

    sepetGuncelle();
}


function sepetGuncelle() {

    let liste = document.getElementById("sepet_listesi");
    let urunler = document.querySelectorAll(".adet");

    let toplam = 0;

    liste.textContent = "";

    for (let urun of urunler) {

        let adet = Number(urun.value);
        let fiyat = Number(urun.dataset.fiyat);

        if (adet > 0) {

            let satir = document.createElement("p");

            satir.textContent = urun.dataset.ad + " x " + adet;

            liste.appendChild(satir);

            toplam = toplam + adet * fiyat;

        }
    }

    if (toplam === 0 && liste.children.length === 0) {
        liste.textContent = "Sepetiniz boş.";
    }

    document.getElementById("toplam").textContent = toplam.toFixed(2);

}


sepetGuncelle();


document.getElementById("siparis_formu").onsubmit = function () {

    let urunler = document.querySelectorAll(".adet");

    for (let urun of urunler) {

        if (Number(urun.value) > 0) {

            document.getElementById("siparis_buton").disabled = true;

            return true;

        }
    }

    alert("Sepetiniz boş.");

    return false;

};