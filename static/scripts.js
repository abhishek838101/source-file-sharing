document.addEventListener("DOMContentLoaded", function () {
    // Fade out flash messages after 5 seconds
    setTimeout(function () {
        let flashMessages = document.querySelectorAll('.alert');
        flashMessages.forEach(function (message) {
            message.classList.add('fade');
        });
    }, 5000);

    // Manual close button for flash messages
    let closeBtns = document.querySelectorAll('.btn-close');
    closeBtns.forEach(function (btn) {
        btn.addEventListener('click', function () {
            let alert = this.closest('.alert');
            alert.style.display = 'none';
        });
    });
});
