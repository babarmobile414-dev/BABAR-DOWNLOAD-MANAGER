
(() => {
    if (window.babarIDMInstalled) return;
    window.babarIDMInstalled = true;

    let panel = null;
    let formats = [];

    function sendRequest(message, callback) {
        chrome.runtime.sendMessage(message, response => {
            if (chrome.runtime.lastError) {
                callback({
                    success: false,
                    error: chrome.runtime.lastError.message
                });
                return;
            }

            callback(response || {
                success: false,
                error: "No response from BABAR IDM"
            });
        });
    }

    function createButton() {
        const player = document.querySelector(
            ".html5-video-container"
        );

        if (!player) return;

        if (player.querySelector("#babar-idm-button")) return;

        player.style.position = "relative";

        const button = document.createElement("button");
        button.id = "babar-idm-button";
        button.textContent = "⬇ BABAR IDM";

        Object.assign(button.style, {
            position: "absolute",
            top: "15px",
            right: "15px",
            zIndex: "999999",
            background: "#e6ad19",
            color: "#10204c",
            border: "2px solid white",
            borderRadius: "8px",
            padding: "10px 15px",
            fontSize: "14px",
            fontWeight: "bold",
            cursor: "pointer"
        });

        button.addEventListener("click", () => {
            showFormats(button);
        });

        player.appendChild(button);
    }

    function showFormats(button) {
        if (panel) panel.remove();

        panel = document.createElement("div");

        Object.assign(panel.style, {
            position: "absolute",
            top: "55px",
            right: "15px",
            width: "260px",
            padding: "15px",
            background: "#101827",
            color: "white",
            border: "2px solid #e6ad19",
            borderRadius: "10px",
            zIndex: "1000000",
            fontSize: "13px",
            fontFamily: "Arial"
        });

        panel.innerHTML = `
            <div style="font-size:17px;font-weight:bold;
                color:#ffcc33;margin-bottom:10px;">
                BABAR DOWNLOAD MANAGER
            </div>
            <div style="margin-bottom:10px;">
                Loading available formats...
            </div>
        `;

        button.parentElement.appendChild(panel);

        sendRequest({
            type: "GET_FORMATS",
            url: location.href
        }, response => {
            if (!panel || !panel.isConnected) return;

            if (!response.success) {
                panel.innerHTML = `
                    <div style="color:#ff7777;">
                        ${escapeText(response.error || "Connection failed")}
                    </div>
                    <button id="babar-close">Close</button>
                `;
                panel.querySelector("#babar-close")
                    .onclick = () => panel.remove();
                return;
            }

            formats = response.formats || [];

            if (!formats.length) {
                panel.textContent = "No downloadable formats found.";
                return;
            }

            panel.innerHTML = `
                <div style="font-size:17px;font-weight:bold;
                    color:#ffcc33;margin-bottom:12px;">
                    Select Video Quality
                </div>
                <select id="babar-quality"
                    style="width:100%;padding:10px;margin-bottom:12px;
                    background:#22324b;color:white;border-radius:6px;">
                </select>
                <button id="babar-download"
                    style="width:100%;padding:11px;
                    background:#159447;color:white;
                    border:0;border-radius:6px;font-weight:bold;">
                    DOWNLOAD
                </button>
                <button id="babar-close"
                    style="width:100%;padding:8px;margin-top:8px;
                    background:#53627a;color:white;border:0;
                    border-radius:6px;">
                    CLOSE
                </button>
                <div id="babar-status"
                    style="margin-top:10px;color:#ffcc33;">
                </div>
            `;

            const select = panel.querySelector("#babar-quality");

            formats.forEach(format => {
                const option = document.createElement("option");
                option.value = format.format_id;
                option.textContent = format.label;
                select.appendChild(option);
            });

            panel.querySelector("#babar-close").onclick = () => {
                panel.remove();
            };

            panel.querySelector("#babar-download").onclick = () => {
                const formatId = select.value;
                const status = panel.querySelector("#babar-status");

                status.textContent = "Sending to BABAR IDM...";

                sendRequest({
                    type: "START_DOWNLOAD",
                    url: location.href,
                    format_id: formatId
                }, result => {
                    if (!panel || !panel.isConnected) return;

                    status.textContent = result.success
                        ? "Download added to BABAR IDM!"
                        : "Error: " + (result.error || "Failed");
                });
            };
        });
    }

    function escapeText(value) {
        const div = document.createElement("div");
        div.textContent = String(value);
        return div.innerHTML;
    }

    function scanPlayer() {
        if (location.hostname.includes("youtube.com")) {
            createButton();
        }
    }

    const observer = new MutationObserver(scanPlayer);
    observer.observe(document.documentElement, {
        childList: true,
        subtree: true
    });

    scanPlayer();
})();
