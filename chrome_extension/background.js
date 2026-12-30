
chrome.downloads.onCreated.addListener(async (item) => {
    if (!item.url ||
        !item.url.startsWith("http")) {
        return;
    }

    try {
        const response = await fetch(
            "http://127.0.0.1:8765/capture",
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
