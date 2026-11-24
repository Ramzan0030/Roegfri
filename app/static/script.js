
let currentToken = null;
let currentRole = null;
let selectedContactButton = null;

const loginForm = document.getElementById("loginForm");
const loginSection = document.getElementById("loginSection");
const dashboard = document.getElementById("dashboard");
const loginError = document.getElementById("loginError");

// Sender forespørgsler til Flask API'et
async function apiRequest(url, options = {}) {
    const headers = {
        "Authorization": "Bearer " + currentToken,
        ...(options.headers || {})
    };

    const response = await fetch(url, {
        ...options,
        headers
    });

    const data = await response.json();

    if (!response.ok) {
        throw new Error(
            data.error || data.message || "Der opstod en fejl."
        );
    }

    return data;
}

// Login
loginForm.addEventListener("submit", async function(event) {
    event.preventDefault();

    const token = document.getElementById("tokenInput").value.trim();
    loginError.textContent = "";

    try {
        const response = await fetch("/api/me", {
            headers: {
                "Authorization": "Bearer " + token
            }
        });

        const user = await response.json();

        if (!response.ok) {
            throw new Error(
                user.message || user.error || "Login mislykkedes."
            );
        }

        currentToken = token;
        currentRole = user.role;

        loginSection.style.display = "none";
        dashboard.style.display = "block";

        document.getElementById("username").textContent = user.username;

        if (currentRole === "user") {
            document.getElementById("roleDescription").textContent =
                "Din personlige oversigt over rygestopforløbet.";

            document.getElementById("userSection").style.display = "block";
            document.getElementById("contactSection").style.display = "none";

            const data = await apiRequest("/api/my-dashboard");
            showUserDashboard(data);

        } else if (currentRole === "contact") {
            document.getElementById("roleDescription").textContent =
                "Oversigt over brugere, der har givet dig samtykke.";

            document.getElementById("userSection").style.display = "none";
            document.getElementById("contactSection").style.display = "block";

            await loadContactUsers();

        } else {
            throw new Error(
                "Denne rolle har ikke adgang til hjemmesidens dashboard."
            );
        }

    } catch (error) {
        currentToken = null;
        currentRole = null;

        dashboard.style.display = "none";
        loginSection.style.display = "flex";

        loginError.textContent = error.message;
    }
});

// Viser brugerens dashboard
function showUserDashboard(data) {
    const planFormContainer =
        document.getElementById("planFormContainer");

    const statusSection =
        document.getElementById("statusSection");

    if (data.daily_status === null) {
        planFormContainer.style.display = "block";
        statusSection.style.display = "none";

    } else {
        planFormContainer.style.display = "none";
        statusSection.style.display = "block";

        showStatus(data.daily_status);
        showChart("consumptionChart", data.chart);
    }
}

// Viser dagens forbrug
function showStatus(status) {
    document.getElementById("dailyLimit").textContent =
        status.daily_limit;

    document.getElementById("consumed").textContent =
        status.consumed;

    document.getElementById("remaining").textContent =
        status.remaining;

    const message = document.getElementById("limitMessage");

    if (status.exceeded) {
        message.className = "warning";
        message.textContent =
            "Du har overskredet din daglige grænse.";

    } else {
        message.className = "success";
        message.textContent =
            "Du er inden for din daglige grænse.";
    }
}

// Fælles funktion til at vise grafer
function showChart(elementId, data) {
    const chart = [
        {
            x: data.dates,
            y: data.consumption,
            name: "Faktisk forbrug",
            type: "bar"
        },
        {
            x: data.dates,
            y: data.daily_limits,
            name: "Daglig grænse",
            type: "scatter",
            mode: "lines+markers"
        }
    ];

    const layout = {
        xaxis: {
            title: "Dato"
        },
        yaxis: {
            title: "Antal cigaretter",
            rangemode: "tozero"
        },
        legend: {
            orientation: "h"
        },
        margin: {
            t: 20,
            b: 50
        }
    };

    Plotly.newPlot(
        elementId,
        chart,
        layout,
        { responsive: true }
    );
}

// Opret nedtrapningsplan
document.getElementById("planForm").addEventListener(
    "submit",
    async function(event) {
        event.preventDefault();

        const dailyLimit = Number(
            document.getElementById("dailyLimitInput").value
        );

        const startDate =
            document.getElementById("startDateInput").value;

        const quitDate =
            document.getElementById("quitDateInput").value;

        const message = document.getElementById("planMessage");
        message.textContent = "";

        try {
            const result = await apiRequest("/api/my-plans", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    daily_limit: dailyLimit,
                    start_date: startDate,
                    quit_date: quitDate
                })
            });

            message.className = "success";
            message.textContent = result.message;

            const dashboardData =
                await apiRequest("/api/my-dashboard");

            showUserDashboard(dashboardData);

        } catch (error) {
            message.className = "error";
            message.textContent = error.message;
        }
    }
);

// Giv samtykke til en kontaktperson
document.getElementById("consentForm").addEventListener(
    "submit",
    async function(event) {
        event.preventDefault();

        const contactUsername =
            document.getElementById("contactUsername").value.trim();

        const message =
            document.getElementById("consentMessage");

        message.textContent = "";

        try {
            const result = await apiRequest("/api/my-consent", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    contact_username: contactUsername
                })
            });

            message.className = "success";
            message.textContent = result.message;

        } catch (error) {
            message.className = "error";
            message.textContent = error.message;
        }
    }
);

// Træk samtykke tilbage
document.getElementById("revokeConsentButton").addEventListener(
    "click",
    async function() {
        const contactUsername =
            document.getElementById("contactUsername").value.trim();

        const message =
            document.getElementById("consentMessage");

        if (!contactUsername) {
            message.className = "error";
            message.textContent =
                "Indtast kontaktpersonens brugernavn først.";
            return;
        }

        try {
            const result = await apiRequest("/api/my-consent", {
                method: "DELETE",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    contact_username: contactUsername
                })
            });

            message.className = "success";
            message.textContent = result.message;

        } catch (error) {
            message.className = "error";
            message.textContent = error.message;
        }
    }
);

// Hent kontaktpersonens brugere
async function loadContactUsers() {
    const list = document.getElementById("contactUsersList");
    list.innerHTML = "";

    try {
        const users = await apiRequest("/api/contact-users");

        if (users.length === 0) {
            list.innerHTML = `
                <p class="empty-message">
                    Ingen brugere har endnu givet dig samtykke.
                </p>
            `;
            return;
        }

        users.forEach(function(user) {
            const button = document.createElement("button");

            button.className = "contact-user-button";
            button.textContent = user.username;

            button.addEventListener("click", function() {
                loadContactDashboard(user, button);
            });

            list.appendChild(button);
        });

    } catch (error) {
        list.textContent = error.message;
    }
}

// Hent en bestemt brugers dashboard
async function loadContactDashboard(user, button) {
    const dashboardContainer =
        document.getElementById("contactUserDashboard");

    const plansContainer =
        document.getElementById("contactPlans");

    try {
        const data = await apiRequest(
            "/api/contact-users/" + user.id + "/dashboard"
        );

        if (selectedContactButton) {
            selectedContactButton.classList.remove("selected");
        }

        selectedContactButton = button;
        button.classList.add("selected");

        dashboardContainer.style.display = "block";

        document.getElementById("selectedContactUsername").textContent =
            "Forbrugsoversigt for " + user.username;

        showChart("contactConsumptionChart", data);

        plansContainer.innerHTML = "";

        if (data.plans.length === 0) {
            plansContainer.textContent =
                "Brugeren har ingen nedtrapningsplaner.";

        } else {
            data.plans.forEach(function(plan) {
                const paragraph = document.createElement("p");

                paragraph.textContent =
                    "Daglig grænse: " + plan.daily_limit +
                    " cigaretter | Start: " + plan.start_date +
                    " | Stopdato: " + plan.quit_date;

                plansContainer.appendChild(paragraph);
            });
        }

    } catch (error) {
        dashboardContainer.style.display = "none";
        alert(error.message);
    }
}

// Log ud
document.getElementById("logoutButton").addEventListener(
    "click",
    function() {
        currentToken = null;
        currentRole = null;
        selectedContactButton = null;

        document.getElementById("tokenInput").value = "";

        document.getElementById("planForm").reset();
        document.getElementById("consentForm").reset();

        document.getElementById("planMessage").textContent = "";
        document.getElementById("consentMessage").textContent = "";

        document.getElementById("userSection").style.display = "none";
        document.getElementById("contactSection").style.display = "none";

        document.getElementById("contactUserDashboard").style.display =
            "none";

        document.getElementById("contactUsersList").innerHTML = "";

        dashboard.style.display = "none";
        loginSection.style.display = "flex";

        loginError.textContent = "";
    }
);

// Sæt startdato til dags dato
const today = new Date();

const localDate = new Date(
    today.getTime() - today.getTimezoneOffset() * 60000
).toISOString().split("T")[0];

document.getElementById("startDateInput").value = localDate;
document.getElementById("startDateInput").min = localDate;
document.getElementById("quitDateInput").min = localDate;

document.getElementById("startDateInput").addEventListener(
    "change",
    function() {
        document.getElementById("quitDateInput").min = this.value;
    }
);
