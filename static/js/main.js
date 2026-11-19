/**
 * CampusEvent 交互脚本
 */

function handleRoleSwitch(select) {
    var val = select.value;
    var form = document.createElement("form");
    form.method = "POST";
    form.action = "/switch-role";

    var roleInput = document.createElement("input");
    roleInput.type = "hidden";
    roleInput.name = "role";

    var idInput = document.createElement("input");
    idInput.type = "hidden";
    idInput.name = "student_id";

    if (val === "admin") {
        roleInput.value = "ADMIN";
    } else {
        roleInput.value = "STUDENT";
        var parts = val.split("_");
        idInput.value = parts[1];
    }

    form.appendChild(roleInput);
    form.appendChild(idInput);
    document.body.appendChild(form);
    form.submit();
}

// 自动淡出提示
document.addEventListener("DOMContentLoaded", function () {
    var alerts = document.querySelectorAll(".alert-success, .alert-info");
    alerts.forEach(function (alertBox) {
        setTimeout(function () {
            alertBox.style.transition = "opacity 0.4s ease";
            alertBox.style.opacity = "0";
            setTimeout(function () {
                if (alertBox.parentElement) {
                    alertBox.remove();
                }
            }, 400);
        }, 5000);
    });
});
