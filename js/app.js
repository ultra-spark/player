// =============================================
// PLAYER
// =============================================



// =============================================
// ELEMENTS
// =============================================

const playerUrl =
    document.getElementById(
        "player-url"
    );


const playerShowDeviceInfo =
    document.getElementById(
        "player-show-device-info"
    );


const playerAudioOutput =
    document.getElementById(
        "player-audio-output"
    );




// =============================================
// ELEMENTS SERVICE
// =============================================

const serviceStatusLed =
    document.getElementById(
        "service-status-led"
    );


const serviceStatusText =
    document.getElementById(
        "service-status-text"
    );


// =============================================
// MESSAGE
// =============================================

function setPlayerStatus(message) {

    playerStatus.textContent =
        message;

}


// =============================================
// STATUT SERVICE
// =============================================

function setServiceStatus(status) {

    if (!serviceStatusLed ||
        !serviceStatusText) {

        return;

    }


    // Supprime les anciens états

    serviceStatusLed.classList.remove(
        "active",
        "installed",
        "inactive",
        "unknown"
    );


    // -----------------------------------------
    // SERVICE ACTIF
    // -----------------------------------------

    if (status === "active") {

        serviceStatusLed.classList.add(
            "active"
        );

        serviceStatusText.textContent =
            "Service actif";

        return;

    }


    // -----------------------------------------
    // SERVICE INSTALLE MAIS ARRETE
    // -----------------------------------------

    if (status === "inactive") {

        serviceStatusLed.classList.add(
            "installed"
        );

        serviceStatusText.textContent =
            "Service installé, arrêté";

        return;

    }


    // -----------------------------------------
    // SERVICE NON INSTALLE
    // -----------------------------------------

    if (status === "not_installed") {

        serviceStatusLed.classList.add(
            "inactive"
        );

        serviceStatusText.textContent =
            "Service non installé";

        return;

    }


    // -----------------------------------------
    // ETAT INCONNU
    // -----------------------------------------

    serviceStatusLed.classList.add(
        "unknown"
    );

    serviceStatusText.textContent =
        "État inconnu";

}


// =============================================
// CHARGEMENT STATUT SERVICE
// =============================================

async function loadServiceStatus() {

    try {

        const response =
            await fetch(
                "/api/applications/player/service-status"
            );


        if (!response.ok) {

            throw new Error(
                "Erreur HTTP " +
                response.status
            );

        }


        const data =
            await response.json();


        if (
            data.success !== true
        ) {

            throw new Error(
                "Réponse invalide"
            );

        }


        setServiceStatus(
            data.status
        );

    }
    catch (error) {

        console.error(
            "Erreur chargement statut service :",
            error
        );


        setServiceStatus(
            "unknown"
        );

    }

}


// =============================================
// CHARGEMENT DES SORTIES AUDIO
// =============================================

async function loadPlayerAudioDevices(selectedOutput = "") {

    if (!playerAudioOutput) {
        console.error("Sélecteur audio introuvable.");
        return;
    }

    playerAudioOutput.innerHTML = "";

    try {

        const response = await fetch("/api/audio/devices");

        if (!response.ok) {
            throw new Error("Erreur HTTP " + response.status);
        }

        const data = await response.json();

        if (
            data.status !== "ok" ||
            !Array.isArray(data.outputs)
        ) {
            throw new Error("Réponse audio invalide.");
        }

        const defaultOption = document.createElement("option");
        defaultOption.value = "";
        defaultOption.textContent = "Sortie audio par défaut";
        playerAudioOutput.appendChild(defaultOption);

        const outputs = data.outputs
            .map(output => {

                const match = String(output.id || "")
                    .match(/^hw:\d+,(\d+)$/);

                const card = String(output.card || "");

                if (
                    !match ||
                    !/^[A-Za-z0-9_-]+$/.test(card)
                ) {
                    console.warn(
                        "Sortie audio ignorée : identifiant invalide",
                        output
                    );
                    return null;
                }

                const id =
                    "hw:CARD=" + card +
                    ",DEV=" + match[1];

                const name = output.name || card;

                let displayName = name;

                if (card === "vc4hdmi0") {
                    displayName = name + " (HDMI 1)";
                }
                else if (card === "vc4hdmi1") {
                    displayName = name + " (HDMI 2)";
                }

                return {
                    id: id,
                    displayName: displayName
                };

            })
            .filter(Boolean);

        outputs.forEach(output => {

            const option = document.createElement("option");

            option.value = output.id;
            option.textContent =
                output.displayName + " (" + output.id + ")";

            playerAudioOutput.appendChild(option);

        });

        if (
            selectedOutput &&
            !outputs.some(output => output.id === selectedOutput)
        ) {

            const option = document.createElement("option");
            option.value = selectedOutput;
            option.textContent =
                "Sortie enregistrée indisponible (" +
                selectedOutput + ")";

            playerAudioOutput.appendChild(option);

        }

        playerAudioOutput.value = selectedOutput || "";
        playerAudioOutput.disabled = false;

        if (outputs.length === 0) {
            defaultOption.textContent =
                "Aucune sortie audio détectée";
        }

    }
    catch (error) {

        console.error(
            "Erreur chargement sorties audio :",
            error
        );

        const option = document.createElement("option");
        option.value = "";
        option.textContent =
            "Impossible de charger les sorties audio";

        playerAudioOutput.appendChild(option);
        playerAudioOutput.disabled = true;

    }

}


// CHARGEMENT CONFIGURATION
// =============================================

async function loadPlayerConfig() {

    try {

        const response =
            await fetch(
                "/api/applications/player/config"
            );


        if (!response.ok) {

            throw new Error(
                "Erreur HTTP " +
                response.status
            );

        }


        const config =
            await response.json();


        playerUrl.value =
            config.url || "";


        playerShowDeviceInfo.checked =
            config.show_device_info === true;

        await loadPlayerAudioDevices(
            config.audio_output || ""
        );

    }
    catch (error) {

        console.error(
            "Erreur chargement configuration Player :",
            error
        );

        setPlayerStatus(
            "Impossible de charger la configuration."
        );

    }

}


// =============================================
// ENREGISTREMENT
// =============================================

async function savePlayerConfig() {

    const saveButton = document.getElementById("player-save");

    if (saveButton && saveButton.disabled) {
        return;
    }

    if (saveButton) {
        saveButton.disabled = true;
    }

    try {

        const response = await fetch(
            "/api/applications/player/config",
            {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    url: playerUrl.value.trim(),
                    show_device_info: playerShowDeviceInfo.checked,
                    audio_output: playerAudioOutput
                        ? playerAudioOutput.value
                        : ""
                })
            }
        );

        if (!response.ok) {
            throw new Error("Erreur HTTP " + response.status);
        }

        const result = await response.json();

        if (result.success !== true) {
            throw new Error("Le serveur n'a pas confirmé la sauvegarde.");
        }

        console.log(
            "Configuration Player enregistrée.",
            playerAudioOutput ? playerAudioOutput.value : ""
        );

        alert("Configuration enregistrée.");

    }
    catch (error) {

        console.error(
            "Erreur sauvegarde configuration Player :",
            error
        );

        alert("Impossible d'enregistrer la configuration.");

    }
    finally {

        if (saveButton) {
            saveButton.disabled = false;
        }

    }

}





// =============================================
// ACTION PLAYER
// =============================================

async function playerAction(action) {

    try {

        const response =
            await fetch(
                "/api/applications/player/" +
                action,
                {
                    method: "POST"
                }
            );


        if (!response.ok) {

            throw new Error(
                "Erreur HTTP " +
                response.status
            );

        }


        // =====================================
        // MESSAGE UNIQUEMENT POUR LE CACHE
        // =====================================

        if (action === "clear-cache") {

            alert(
                "Cache du Player vidé."
            );

        }


        // =====================================
        // ACTUALISATION DU VOYANT DE SERVICE
        // =====================================

        if (
            action === "start" ||
            action === "stop" ||
            action === "restart"
        ) {

            setTimeout(
                loadServiceStatus,
                500
            );

        }

    }
    catch (error) {

        console.error(
            "Erreur commande Player :",
            error
        );

        alert(
            "Impossible d'exécuter la commande."
        );

    }

}





// =============================================
// ACTION SERVICE
// =============================================

async function serviceAction(action) {

    try {

        const response =
            await fetch(
                "/api/applications/player/" +
                action,
                {

                    method: "POST"

                }
            );


        if (!response.ok) {

            throw new Error(
                "Erreur HTTP " +
                response.status
            );

        }


        const data =
            await response.json();


        if (
            data.success !== true
        ) {

            throw new Error(
                data.status ||
                "Erreur service"
            );

        }


        // Actualise immédiatement le voyant

        await loadServiceStatus();


    }
    catch (error) {

        console.error(
            "Erreur action service Player :",
            error
        );


        setPlayerStatus(
            "Impossible d'exécuter l'action du service."
        );

    }

}


// =============================================
// EVENEMENTS
// =============================================


// ---------------------------------------------
// ENREGISTRER
// ---------------------------------------------

document
    .getElementById("player-save")
    .addEventListener(
        "click",
        savePlayerConfig
    );


// ---------------------------------------------
// DEMARRER
// ---------------------------------------------

document
    .getElementById("player-start")
    .addEventListener(
        "click",
        () => {

            playerAction(
                "start"
            );

        }
    );


// ---------------------------------------------
// ARRETER
// ---------------------------------------------

document
    .getElementById("player-stop")
    .addEventListener(
        "click",
        () => {

            playerAction(
                "stop"
            );

        }
    );


// ---------------------------------------------
// REDÉMARRER
// ---------------------------------------------

document
    .getElementById("player-restart")
    .addEventListener(
        "click",
        () => {

            playerAction(
                "restart"
            );

        }
    );


// ---------------------------------------------
// VIDER LE CACHE
// ---------------------------------------------

document
    .getElementById("player-clear-cache")
    .addEventListener(
        "click",
        () => {

            playerAction(
                "clear-cache"
            );

        }
    );


// ---------------------------------------------
// INSTALLER SERVICE
// ---------------------------------------------

if (
    document.getElementById("install-service")
) {

    document
        .getElementById("install-service")
        .addEventListener(
            "click",
            () => {

                serviceAction(
                    "install-service"
                );

            }
        );

}


// ---------------------------------------------
// DESINSTALLER SERVICE
// ---------------------------------------------

if (
    document.getElementById("uninstall-service")
) {

    document
        .getElementById("uninstall-service")
        .addEventListener(
            "click",
            () => {

                serviceAction(
                    "uninstall-service"
                );

            }
        );

}




// =============================================
// VERSION
// =============================================

async function loadVersion() {
    try {

        const response =
            await fetch(
                "/applications/player/version.json"
            );




        if (!response.ok) {

            throw new Error(
                "Erreur HTTP " +
                response.status
            );

        }


        const data =
            await response.json();




        const version =
            document.getElementById(
                "player-version"
            );


        if (version) {

            version.textContent =
                data.version || "Inconnue";

        }



    }
    catch (error) {

        console.error(
            "Erreur chargement version :",
            error
        );

    }

}







// ---------------------------------------------
// CHANGELOG PLAYER
// ---------------------------------------------

const changelogLink =
    document.getElementById(
        "player-show-changelog"
    );

const changelogModal =
    document.getElementById(
        "player-changelog-modal"
    );

const closeChangelog =
    document.getElementById(
        "player-close-changelog"
    );


if (changelogLink) {

    changelogLink.onclick =
        function (event) {

            event.preventDefault();

            loadChangelog();

        };

}


if (closeChangelog) {

    closeChangelog.onclick =
        function () {

            changelogModal.style.display =
                "none";

        };

}




















// =============================================
// CHANGELOG
// =============================================

function loadChangelog() {

    fetch("/applications/player/CHANGELOG.md")
        .then(response => {

            if (!response.ok) {

                throw new Error(
                    "Erreur HTTP " +
                    response.status
                );

            }

            return response.text();

        })
        .then(changelog => {

            const modal =
                document.getElementById(
                    "player-changelog-modal"
                );

            const content =
                document.getElementById(
                    "player-changelog-content"
                );

            if (!modal || !content) {

                console.error(
                    "Éléments de la modale introuvables."
                );

                return;
            }

            content.innerHTML =
                marked.parse(changelog);

            modal.style.display =
                "flex";

        })
        .catch(error => {

            console.error(
                "Erreur chargement changelog :",
                error
            );

        });

}













// =============================================
// INITIALISATION
// =============================================

loadPlayerConfig();
loadServiceStatus();
loadVersion();
