/* ==================================================
   VISION HOUSE - SERVICE WORKER
   VERSION 0.1.0
   PROGRESSIVE WEB APP
================================================== */

"use strict";

/* ==================================================
   01 - CONFIGURATION
================================================== */

const APP_VERSION = "0.1.0";

const CACHE_PREFIX = "vision-house-";

const STATIC_CACHE =
    CACHE_PREFIX + "static-" + APP_VERSION;

const STATIC_ASSETS = [

    "/static/style.css",
    "/static/manifest.json",
    "/static/icons/icon-192.png",
    "/static/icons/icon-512.png",
    "/static/icons/icon-maskable-512.png"

];

const ALLOWED_ASSETS = new Set(STATIC_ASSETS);

/* ==================================================
   02 - INSTALLATION
================================================== */

self.addEventListener("install", function (event) {

    event.waitUntil(

        (async function () {

            const cache =
                await caches.open(STATIC_CACHE);

            await cache.addAll(STATIC_ASSETS);

            await self.skipWaiting();

        })()

    );

});

/* ==================================================
   03 - ACTIVATION ET NETTOYAGE
================================================== */

self.addEventListener("activate", function (event) {

    event.waitUntil(

        (async function () {

            const cacheNames = await caches.keys();

            await Promise.all(

                cacheNames

                    .filter(function (name) {

                        return (
                            name.startsWith(CACHE_PREFIX) &&
                            name !== STATIC_CACHE
                        );

                    })

                    .map(function (name) {

                        return caches.delete(name);

                    })

            );

            await self.clients.claim();

        })()

    );

});

/* ==================================================
   04 - PAGE HORS CONNEXION
================================================== */

function offlineResponse() {

    const html = `
        <!DOCTYPE html>

        <html lang="fr">

        <head>

            <meta charset="UTF-8">

            <meta name="viewport"
                  content="width=device-width,
                  initial-scale=1.0,
                  viewport-fit=cover">

            <meta name="theme-color"
                  content="#090a0c">

            <title>
                Hors connexion | Vision House
            </title>

            <style>

                * {
                    box-sizing: border-box;
                }

                body {

                    margin: 0;

                    min-height: 100vh;
                    min-height: 100dvh;

                    display: flex;

                    align-items: center;

                    justify-content: center;

                    padding: 24px;

                    background: #090a0c;

                    color: #f5f5f7;

                    font-family:
                        -apple-system,
                        BlinkMacSystemFont,
                        "Segoe UI",
                        sans-serif;

                }

                .container {

                    width: 100%;

                    max-width: 420px;

                    text-align: center;

                }

                .logo {

                    display: flex;

                    align-items: center;

                    justify-content: center;

                    width: 76px;

                    height: 76px;

                    margin: 0 auto 24px;

                    background: #f5f5f7;

                    color: #090a0c;

                    border-radius: 20px;

                    font-size: 32px;

                    font-weight: 850;

                }

                .brand {

                    font-size: 13px;

                    letter-spacing: 3px;

                    font-weight: 700;

                }

                .card {

                    margin-top: 30px;

                    padding: 26px 20px;

                    background: #15171c;

                    border: 1px solid #282b32;

                    border-radius: 20px;

                }

                h1 {

                    font-size: 24px;

                    letter-spacing: -0.5px;

                }

                p {

                    color: #b3b5bf;

                    font-size: 14px;

                    line-height: 1.7;

                }

                .status {

                    display: inline-flex;

                    align-items: center;

                    gap: 8px;

                    padding: 8px 12px;

                    background: #352022;

                    color: #ff7777;

                    border-radius: 8px;

                    font-size: 12px;

                }

                .dot {

                    width: 8px;

                    height: 8px;

                    border-radius: 50%;

                    background: #ff7777;

                }

                button {

                    width: 100%;

                    min-height: 50px;

                    margin-top: 18px;

                    padding: 14px;

                    background: #f5f5f7;

                    color: #090a0c;

                    border: none;

                    border-radius: 10px;

                    font-size: 14px;

                    font-weight: 650;

                    cursor: pointer;

                }

                button:focus-visible {

                    outline: 2px solid #8caaff;

                    outline-offset: 4px;

                }

                footer {

                    margin-top: 30px;

                    color: #9295a1;

                    font-size: 11px;

                    line-height: 1.8;

                }

            </style>

        </head>

        <body>

            <main class="container">

                <div class="logo">VH</div>

                <div class="brand">
                    VISION HOUSE
                </div>

                <div class="card">

                    <div class="status">

                        <span class="dot"></span>

                        Hors connexion

                    </div>

                    <h1>
                        Connexion indisponible
                    </h1>

                    <p>

                        Vision House ne parvient pas
                        à communiquer avec son serveur.

                        Vérifiez votre connexion Internet
                        avant de reprendre votre activité.

                    </p>

                    <p>

                        Pour protéger vos données,
                        les informations commerciales
                        ne sont pas conservées
                        dans le cache de l'application.

                    </p>

                    <button type="button"
                            onclick="window.location.replace('/')">

                        Réessayer la connexion

                    </button>

                </div>

                <footer>

                    VISION HOUSE<br>

                    Une vision commune.
                    Des résultats mesurables.

                </footer>

            </main>

        </body>

        </html>
    `;

    return new Response(html, {

        status: 503,

        statusText: "Service Unavailable",

        headers: {

            "Content-Type": "text/html; charset=UTF-8",

            "Cache-Control": "no-store"

        }

    });

}

/* ==================================================
   05 - GESTION DES REQUETES
================================================== */

self.addEventListener("fetch", function (event) {

    const request = event.request;

    const url = new URL(request.url);

    // Ne jamais intercepter les enregistrements,
    // modifications, ventes ou autres requetes POST.

    if (request.method !== "GET") {

        return;

    }

    // Ne jamais mettre en cache les ressources
    // provenant de domaines externes.

    if (url.origin !== self.location.origin) {

        return;

    }

    /* ==============================================
       RESSOURCES STATIQUES AUTORISEES
    ============================================== */

    if (ALLOWED_ASSETS.has(url.pathname)) {

        event.respondWith(

            (async function () {

                const cache =
                    await caches.open(STATIC_CACHE);

                try {

                    const response = await fetch(

                        request,

                        { cache: "no-cache" }

                    );

                    if (response.ok) {

                        await cache.put(

                            request,

                            response.clone()

                        );

                    }

                    return response;

                } catch (error) {

                    const cached =
                        await cache.match(request);

                    if (cached) {

                        return cached;

                    }

                    return new Response(

                        "Ressource indisponible",

                        {

                            status: 503,

                            headers: {

                                "Content-Type":
                                    "text/plain; charset=UTF-8"

                            }

                        }

                    );

                }

            })()

        );

        return;

    }

    /* ==============================================
       PAGES PRIVEES : RESEAU UNIQUEMENT
    ============================================== */

    if (request.mode === "navigate") {

        event.respondWith(

            (async function () {

                try {

                    return await fetch(

                        request,

                        { cache: "no-store" }

                    );

                } catch (error) {

                    return offlineResponse();

                }

            })()

        );

        return;

    }

    // Les autres requetes restent gerees normalement
    // par le navigateur, sans cache Service Worker.

});

/* ==================================================
   06 - COMMUNICATION AVEC L'APPLICATION
================================================== */

self.addEventListener("message", function (event) {

    if (!event.data) {

        return;

    }

    if (event.data.type === "GET_VERSION") {

        if (event.source) {

            event.source.postMessage({

                type: "APP_VERSION",

                version: APP_VERSION

            });

        }

    }

});

/* ==================================================
   FIN DU SERVICE WORKER VISION HOUSE
================================================== */
