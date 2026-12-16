(function () {
    function labelChangelistCells() {
        var table = document.getElementById("result_list");
        if (!table) return;

        var headerCells = table.querySelectorAll("thead tr th");
        if (!headerCells.length) return;

        var labels = Array.prototype.map.call(headerCells, function (th) {
            var textEl = th.querySelector(".text") || th;
            return (textEl.textContent || "").replace(/\s+/g, " ").trim();
        });

        var rows = table.querySelectorAll("tbody tr.data-row");
        rows.forEach(function (row) {
            Array.prototype.forEach.call(row.children, function (cell, idx) {
                if (cell.classList.contains("action-checkbox")) return;
                if (labels[idx] && !cell.getAttribute("data-label")) {
                    cell.setAttribute("data-label", labels[idx]);
                }
            });
        });
    }

    function bindLiveImagePreviews() {
        document.addEventListener("change", function (event) {
            var input = event.target;
            if (!input || input.tagName !== "INPUT" || input.type !== "file") return;
            var file = input.files && input.files[0];
            if (!file || !file.type || !file.type.startsWith("image/")) return;

            var container = input.closest(".inline-related") || input.closest("fieldset") || input.parentElement;
            if (!container) return;

            var previewBox = container.querySelector(".ag-img-preview-box");
            if (!previewBox) {
                previewBox = document.createElement("div");
                previewBox.className = "ag-img-preview-box";
                previewBox.style.marginTop = "0.5rem";
                input.insertAdjacentElement("afterend", previewBox);
            }

            var objectUrl = URL.createObjectURL(file);
            previewBox.innerHTML =
                '<img src="' + objectUrl + '" alt="Selected image preview" class="ag-img-preview">' +
                '<span class="ag-img-preview-caption">New image ready &middot; save to upload</span>';
        });
    }

    function ensureMobileCreatorBottomNav() {
        var path = window.location.pathname || "";
        if (!path.startsWith("/admin/") || path.startsWith("/admin/login")) return;
        if (document.querySelector(".ag-admin-bottom-nav")) return;

        var nav = document.createElement("nav");
        nav.className = "ag-admin-bottom-nav";
        nav.setAttribute("aria-label", "Creator quick navigation");

        var items = [
            { href: "/admin/", icon: "dashboard", label: "Studio", active: path === "/admin/" },
            { href: "/admin/orders/order/", icon: "receipt_long", label: "Orders", active: path.startsWith("/admin/orders/") },
            { href: "/admin/catalog/product/", icon: "palette", label: "Artworks", active: path.startsWith("/admin/catalog/") },
            { href: "/admin/payments/paymentsubmission/", icon: "payments", label: "Payments", active: path.startsWith("/admin/payments/") }
        ];

        nav.innerHTML = items.map(function (item) {
            return (
                '<a href="' + item.href + '" class="ag-admin-tab' + (item.active ? " is-active" : "") + '">' +
                    '<span class="material-symbols-outlined" aria-hidden="true">' + item.icon + "</span>" +
                    '<span class="ag-admin-tab-label">' + item.label + "</span>" +
                "</a>"
            );
        }).join("");

        document.body.appendChild(nav);
    }

    function ensureDesktopQuickNav() {
        var path = window.location.pathname || "";
        if (!path.startsWith("/admin/") || path.startsWith("/admin/login")) return;
        var headerInner = document.getElementById("header-inner");
        if (!headerInner || headerInner.querySelector(".ag-desktop-quick-nav")) return;

        var items = [
            { href: "/admin/", label: "Studio", active: path === "/admin/" },
            { href: "/admin/orders/order/", label: "Orders", active: path.startsWith("/admin/orders/") },
            { href: "/admin/catalog/product/", label: "Artworks", active: path.startsWith("/admin/catalog/") },
            { href: "/admin/payments/paymentsubmission/", label: "Payments", active: path.startsWith("/admin/payments/") }
        ];

        var bar = document.createElement("nav");
        bar.className = "ag-desktop-quick-nav";
        bar.setAttribute("aria-label", "Studio quick links");
        bar.innerHTML = items.map(function (item) {
            return '<a href="' + item.href + '" class="ag-desktop-quick-link' + (item.active ? " is-active" : "") + '">' + item.label + "</a>";
        }).join("");

        headerInner.appendChild(bar);
    }

    document.addEventListener("DOMContentLoaded", function () {
        labelChangelistCells();
        bindLiveImagePreviews();
        ensureMobileCreatorBottomNav();
        ensureDesktopQuickNav();
    });
    document.addEventListener("htmx:afterSwap", labelChangelistCells);
})();
