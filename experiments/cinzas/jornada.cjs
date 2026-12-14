// Build the offline walkthrough from the five boss rooms of the sibling atlas.
const {chromium} = require("playwright-core");
const {pathToFileURL} = require("node:url");
const {readFileSync, writeFileSync} = require("node:fs");
const path = require("node:path");

async function build(directory) {
    const browser = await chromium.launch({channel: "chrome"});
    try {
        const page = await browser.newPage();
        await page.context().setOffline(true);
        const atlas = path.join(directory, "Atlas-Jogavel.html");
        await page.goto(pathToFileURL(atlas).href + "#0-12-0");
        await page.waitForSelector('[data-current="0-12-0"]');
        const art = await page.evaluate(async () => {
            const rows = [];
            for (let i = 0; i < 5; i++) {
                num = 12 + i * 8;
                await draw();
                rows.push({
                    image: document.querySelector("#view").toDataURL(),
                    sprite: sprite(i, 3).toDataURL(),
                    boss: names[i][3],
                    room: pages[0][num - 1].name
                });
            }
            return rows;
        });
        const template = readFileSync(path.join(__dirname, "jornada.html"), "utf8");
        writeFileSync(path.join(directory, "Jornada-Nightmare.html"),
                      template.replace("/*ART*/null", () => JSON.stringify(art)));
    } finally {
        await browser.close();
    }
}
build(process.argv[2]).catch(error => {
    console.error(error);
    process.exitCode = 1;
});
