const form = document.querySelector("#period")
const result = document.querySelector("#result")
const labels = document.querySelectorAll(".state")
let version = 0

function resetStatus() {
    version++
    result.textContent = ""
    result.className = ""

    for (const label of labels) {
        label.textContent = "Характеристики"
        label.className = "state"
        label.closest(".pc").querySelector(".book").hidden = true
    }
}

form.addEventListener("input", resetStatus)

form.addEventListener("submit", async event => {
    event.preventDefault()

    resetStatus()

    const current = version
    const params = new URLSearchParams(new FormData(form))

    result.textContent = "Проверяем..."

    try {
        const response = await fetch("/api/availability?" + params, {
            cache: "no-store"
        })

        const data = await response.json()

        if (current !== version) return

        if (!response.ok) {
            result.className = "busy"
            result.textContent = typeof data.detail === "string"
                ? data.detail
                : "Проверь дату и время"
            return
        }

        for (const label of labels) {
            const free = data.free.includes(Number(label.dataset.id))

            label.textContent = free ? "Свободен" : "Недоступен"
            label.classList.add(free ? "free" : "busy")

            const button = label.closest(".pc").querySelector(".book")

            button.hidden = !free

            if (!free) continue

            const price = Number(button.dataset.price) * Number(params.get("hours"))

            button.dataset.total = price
            button.textContent = "Забронировать за " + price + " ₽"
        }

        result.textContent = "Свободных ПК: " + data.free.length
    } catch {
        if (current === version) {
            result.textContent = "Не удалось проверить места"
        }
    }
})

async function book(button) {
    const data = new FormData(form)

    data.set("computer_id", button.value)
    data.set("shown_price", button.dataset.total)

    resetStatus()
    form.inert = true
    result.textContent = "Оформляем бронь..."

    try {
        const response = await fetch("/bookings", {
            method: "POST",
            body: data
        })

        if (response.redirected) {
            window.location.href = "/login"
            return
        }

        const answer = await response.json()

        result.className = response.ok ? "free" : "busy"
        if (response.ok) {
            result.textContent = "ПК №" + button.dataset.number +
                " забронирован. Стоимость: " + answer.price + " ₽"
        } else {
            result.textContent = typeof answer.detail === "string"
                ? answer.detail : "Проверь данные брони"
        }

    } catch {
        result.className = "busy"
        result.textContent = "Не удалось получить ответ сервера"
    } finally {
        form.inert = false
        result.scrollIntoView({block: "nearest"})
    }
}

for (const button of document.querySelectorAll(".book")) {
    button.addEventListener("click", () => book(button))
}
