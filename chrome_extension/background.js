
const IDM_SERVER = "http://127.0.0.1:8765";

async function sendToBabarIDM(endpoint, data) {
    const response = await fetch(IDM_SERVER + endpoint, {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify(data)
    });

    const result = await response.json();

    if (!response.ok) {
        throw new Error(result.error || "BABAR IDM connection failed");
    }

    return result;
}

// YouTube se format list mangwana
chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {

    if (
        message.type !== "GET_FORMATS" &&
        message.type !== "START_DOWNLOAD"
    ) {
        return false;
    }

    (async () => {
        try {
            const url = new URL(message.url);

            if (
                url.protocol !== "https:" ||
                !["youtube.com", "www.youtube.com", "m.youtube.com"]
                    .includes(url.hostname)
            ) {
                throw new Error("Invalid YouTube URL");
            }

            let result;

            if (message.type === "GET_FORMATS") {
                result = await sendToBabarIDM(
                    "/youtube/formats",
                    { url: message.url }
                );
            }

            if (message.type === "START_DOWNLOAD") {
                result = await sendToBabarIDM(
                    "/youtube/download",
                    {
                        url: message.url,
                        format_id: message.format_id
                    }
                );
            }

            sendResponse({
                success: true,
                ...result
            });

        } catch (error) {
            sendResponse({
                success: false,
                error: error.message
            });
        }
    })();

    return true;
});

// Chrome ke normal downloads BABAR IDM ko bhejna
chrome.downloads.onCreated.addListener(async (item) => {

    if (!item.url || !item.url.startsWith("http")) {
        return;
    }

    try {
        const response = await fetch(
            IDM_SERVER + "/capture",
            {
                method: "POST",
                headers: {
                    "Content-Type": "text/plain"
                },
                body: item.url
            }
        );

        if (response.ok) {
            await chrome.downloads.cancel(item.id);

            await chrome.downloads.erase({
                id: item.id
            });
        }

    } catch (error) {
        console.log(
            "BABAR IDM connection failed:",
            error
        );
    }
});
