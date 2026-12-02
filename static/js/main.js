// Cloud Platter Main JavaScript
document.addEventListener('DOMContentLoaded', () => {
    // 1. Auto-dismiss Bootstrap alert messages after 5 seconds
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(alert => {
        setTimeout(() => {
            const bsAlert = new bootstrap.Alert(alert);
            bsAlert.close();
        }, 5000);
    });

    // 2. Client-side Real-time Search on Menu Items
    const searchInput = document.getElementById('menuSearchInput');
    if (searchInput) {
        searchInput.addEventListener('input', (e) => {
            const query = e.target.value.toLowerCase().trim();
            const dishCards = document.querySelectorAll('.menu-dish-col');

            dishCards.forEach(col => {
                const dishName = col.querySelector('.dish-title')?.textContent.toLowerCase() || '';
                const dishDesc = col.querySelector('.dish-desc')?.textContent.toLowerCase() || '';
                const dishCategory = col.getAttribute('data-category')?.toLowerCase() || '';

                if (dishName.includes(query) || dishDesc.includes(query) || dishCategory.includes(query)) {
                    col.style.display = 'block';
                } else {
                    col.style.display = 'none';
                }
            });
        });
    }

    // 3. Auto Refresh for Kitchen Display System (KDS)
    const kdsBoard = document.getElementById('kds-container');
    if (kdsBoard) {
        const refreshTimerElement = document.getElementById('kds-refresh-timer');
        let secondsLeft = 30;

        setInterval(() => {
            secondsLeft--;
            if (refreshTimerElement) {
                refreshTimerElement.textContent = `Auto-refresh in ${secondsLeft}s`;
            }
            if (secondsLeft <= 0) {
                window.location.reload();
            }
        }, 1000);
    }

    // 4. Styled Alert Helper & File Upload Validator (Images & Documents)
    const showStyledAlert = (title, message) => {
        const modalEl = document.getElementById('cpConfirmModal');
        if (!modalEl || typeof bootstrap === 'undefined') return;
        document.getElementById('cpConfirmTitle').textContent = title;
        document.getElementById('cpConfirmMessage').textContent = message;
        document.getElementById('cpModalCancelBtn').style.display = 'none';
        const confirmBtn = document.getElementById('cpModalConfirmBtn');
        confirmBtn.textContent = 'OK';
        confirmBtn.className = 'btn btn-primary-custom rounded-3 px-4 fw-semibold';
        confirmBtn.onclick = () => bootstrap.Modal.getInstance(modalEl)?.hide();
        new bootstrap.Modal(modalEl).show();
    };

    const fileInputs = document.querySelectorAll('input[type="file"]');
    fileInputs.forEach(input => {
        input.addEventListener('change', function() {
            const file = this.files[0];
            if (file) {
                const maxSizeBytes = 10 * 1024 * 1024; // 10MB limit
                if (file.size > maxSizeBytes) {
                    showStyledAlert('File Too Large', 'Maximum allowed file size is 10MB. Please choose a smaller file.');
                    this.value = '';
                    return;
                }
                
                // Show file name feedback if label exists
                const feedbackEl = document.getElementById(`${this.id}-feedback`);
                if (feedbackEl) {
                    feedbackEl.textContent = `Selected: ${file.name} (${(file.size / 1024).toFixed(1)} KB)`;
                }
            }
        });
    });

    // 6. Styled Bootstrap 5 Confirmation Modal for all [data-confirm] elements
    const modalEl = document.getElementById('cpConfirmModal');
    if (modalEl && typeof bootstrap !== 'undefined') {
        const titleEl = document.getElementById('cpConfirmTitle');
        const msgEl = document.getElementById('cpConfirmMessage');
        const iconWrap = document.getElementById('cpModalIconWrap');
        const iconEl = document.getElementById('cpModalIcon');
        const cancelBtn = document.getElementById('cpModalCancelBtn');
        const confirmBtn = document.getElementById('cpModalConfirmBtn');

        const openConfirmModal = (triggerEl, onConfirm) => {
            const msg = triggerEl.getAttribute('data-confirm') || 'Are you sure you want to proceed?';
            const title = triggerEl.getAttribute('data-confirm-title') || 'Confirm Action';
            const btnText = triggerEl.getAttribute('data-confirm-btn') || 'Yes, Proceed';
            const style = triggerEl.getAttribute('data-confirm-style') || 'danger';

            titleEl.textContent = title;
            msgEl.textContent = msg;
            cancelBtn.style.display = 'inline-block';
            confirmBtn.textContent = btnText;

            if (style === 'warning') {
                iconWrap.className = 'rounded-circle d-flex align-items-center justify-content-center bg-warning bg-opacity-25 text-warning';
                iconEl.className = 'bi bi-arrow-counterclockwise fs-4';
                confirmBtn.className = 'btn btn-warning text-dark rounded-3 px-4 fw-semibold';
            } else {
                iconWrap.className = 'rounded-circle d-flex align-items-center justify-content-center bg-danger bg-opacity-10 text-danger';
                iconEl.className = 'bi bi-exclamation-triangle-fill fs-4';
                confirmBtn.className = 'btn btn-danger rounded-3 px-4 fw-semibold';
            }

            const bsModal = bootstrap.Modal.getOrCreateInstance(modalEl);
            confirmBtn.onclick = () => {
                bsModal.hide();
                onConfirm();
            };
            bsModal.show();
        };

        document.addEventListener('submit', (e) => {
            const form = e.target;
            if (form.hasAttribute('data-confirm') && !form.dataset.confirmed) {
                e.preventDefault();
                openConfirmModal(form, () => {
                    form.dataset.confirmed = '1';
                    form.submit();
                });
            }
        });

        document.addEventListener('click', (e) => {
            const target = e.target.closest('a[data-confirm], button[data-confirm]');
            if (!target) return;

            if (target.tagName === 'A') {
                e.preventDefault();
                openConfirmModal(target, () => {
                    window.location.href = target.href;
                });
            } else if (target.tagName === 'BUTTON' && target.form && !target.dataset.confirmed) {
                e.preventDefault();
                openConfirmModal(target, () => {
                    if (target.name) {
                        const hidden = document.createElement('input');
                        hidden.type = 'hidden';
                        hidden.name = target.name;
                        hidden.value = target.value;
                        target.form.appendChild(hidden);
                    }
                    target.form.submit();
                });
            }
        });
    }

    // 5. Client-side Phone Number Sanitation
    const phoneInputs = document.querySelectorAll('input[name="customer_phone"], input[name="phone"]');
    phoneInputs.forEach(input => {
        input.addEventListener('input', function() {
            this.value = this.value.replace(/[^0-9+\-\s]/g, '');
        });
    });
});
