async function detectPhishing() {

    const message =
        document.getElementById("message").value;

    const response = await fetch('/predict', {

        method: 'POST',

        headers: {
            'Content-Type': 'application/json'
        },

        body: JSON.stringify({
            message: message
        })
    });

    const data = await response.json();

    document.getElementById("result").innerText =
        data.result;

    document.getElementById("confidence").innerText =
        "Confidence: " + data.confidence + "%";
}