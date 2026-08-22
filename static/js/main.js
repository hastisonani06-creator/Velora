// Main JavaScript for Hasti Online Shopping Website

document.addEventListener('DOMContentLoaded', function() {

    // Auto-dismiss alert messages after 5 seconds
    const alerts = document.querySelectorAll('.alert-dismissible');
    alerts.forEach(function(alert) {
        setTimeout(function() {
            const bsAlert = new bootstrap.Alert(alert);
            bsAlert.close();
        }, 5000);
    });

    // Product Gallery Image Switcher
    const mainImg = document.getElementById('mainProductImg');
    const thumbnails = document.querySelectorAll('.gallery-thumb');

    if (mainImg && thumbnails.length > 0) {
        thumbnails.forEach(thumb => {
            thumb.addEventListener('click', function() {
                mainImg.src = this.src;
                thumbnails.forEach(t => t.classList.remove('active'));
                this.classList.add('active');
            });
        });
    }

    // Product Quantity Counter Control
    const qtyInput = document.getElementById('productQtyInput');
    const btnMinus = document.getElementById('qtyBtnMinus');
    const btnPlus = document.getElementById('qtyBtnPlus');

    if (qtyInput && btnMinus && btnPlus) {
        const maxStock = parseInt(qtyInput.getAttribute('max')) || 999;
        
        btnMinus.addEventListener('click', function() {
            let val = parseInt(qtyInput.value) || 1;
            if (val > 1) {
                qtyInput.value = val - 1;
            }
        });

        btnPlus.addEventListener('click', function() {
            let val = parseInt(qtyInput.value) || 1;
            if (val < maxStock) {
                qtyInput.value = val + 1;
            } else {
                alert(`Maximum available stock reached (${maxStock}).`);
            }
        });
    }

});
