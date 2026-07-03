document.addEventListener("DOMContentLoaded", () => {
    const MAX_PHOTO_BYTES = 200 * 1024;

    const photoInput = document.getElementById("photo-input");
    if (photoInput) {
        const errorEl = document.getElementById("photo-error");
        photoInput.addEventListener("change", () => {
            const file = photoInput.files[0];
            if (file && file.size > MAX_PHOTO_BYTES) {
                errorEl.textContent = "Размер фото превышает 200 КБ";
                errorEl.classList.remove("hidden");
                photoInput.value = "";
            } else {
                errorEl.textContent = "";
                errorEl.classList.add("hidden");
            }
        });
    }

    document.querySelectorAll("form.js-confirm-delete").forEach((form) => {
        form.addEventListener("submit", (event) => {
            if (!confirm("Удалить сотрудника?")) {
                event.preventDefault();
            }
        });
    });
});
