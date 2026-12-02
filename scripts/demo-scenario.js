// Нэг жишээг эхнээс нь дуустал локал EVM дээр бодит гэрээгээр ажиллуулна:  npm run demo
const { ethers, network } = require("hardhat");
const crypto = require("crypto");

const sha = (s) => "0x" + crypto.createHash("sha256").update(s).digest("hex");
const eth = (x) => ethers.formatEther(x) + " ETH";
const log = (who, msg) => console.log(`[${who.padEnd(10)}] ${msg}`);

async function main() {
  const [company, inspector, community, fund] = await ethers.getSigners();
  const c = await (await ethers.getContractFactory("GreenCollateral")).deploy();
  const t0 = Date.now();

  // 1. Компани талбай бүртгэж, барьцаа түгжинэ
  const deadline = (await ethers.provider.getBlock("latest")).timestamp + 365 * 86400;
  await c.connect(company).createSite(
    "MV-017342", sha('{"type":"Polygon","coordinates":[[[105.91,43.57],[105.92,43.57],[105.92,43.58],[105.91,43.58]]]}'),
    inspector, community, fund, deadline,
    ["Техникийн нөхөн сэргээлт", "Биологийн нөхөн сэргээлт", "Хүлээн авах комисс"], [3000, 3000, 4000], [0, 200, 0],
    { value: ethers.parseEther("10") }
  );
  log("Компани", "Говь Майнинг ХХК, лиценз MV-017342, 12 га — 10 ETH барьцаа түгжлээ (30/30/40%)");

  // 2. Техникийн нөхөн сэргээлт
  await c.connect(company).submitEvidence(1, 0, sha("akt-tech-2026-06.pdf + gps-photo-01.jpg"));
  log("Компани", "1-р үе шат: техникийн акт + GPS зураг илгээв (hash гинжинд, файл гадна)");
  await c.connect(inspector).inspectorApprove(1, 0, 0);
  log("Байцаагч", "Нотолгоо шалгаж батлав");
  let tx = await c.connect(community).communityApprove(1, 0);
  log("Иргэд", "QR уншуулж газар дээр нь шалгаад батлав");
  log("Гэрээ", `30% суллагдав → компанид ${eth((await c.sites(1)).released)}`);

  // 3. Биологийн нөхөн сэргээлт — NDVI
  await c.connect(company).submitEvidence(1, 1, sha("sentinel2-2026-08-NDVI.tif"));
  try { await c.connect(inspector).inspectorApprove(1, 1, 150); }
  catch { log("Гэрээ", "NDVI 0.15 < босго 0.20 → батлах боломжгүй (татгалзав)"); }
  await c.connect(inspector).inspectorApprove(1, 1, 270);
  log("Байцаагч", "NDVI 0.08 → 0.27 (босго 0.20) — батлав");
  await c.connect(community).communityApprove(1, 1);
  log("Гэрээ", `2-р хэсэг суллагдав → нийт ${eth((await c.sites(1)).released)}`);

  // 4. Луйврын оролдлого: нэг зургийг өөр лицензэд дахин ашиглах
  await c.connect(company).createSite("MV-020011", sha("other-area"), inspector, community, fund, deadline,
    ["Техникийн нөхөн сэргээлт"], [10000], [0], { value: ethers.parseEther("5") });
  const tCatch = Date.now();
  tx = await c.connect(company).submitEvidence(2, 0, sha("akt-tech-2026-06.pdf + gps-photo-01.jpg"));
  const rc = await tx.wait();
  const ev = rc.logs.map((l) => c.interface.parseLog(l)).find((e) => e && e.name === "DuplicateBlocked");
  log("Гэрээ", `⚠ ДАВХАР НОТОЛГОО: MV-020011-д ашиглах гэсэн зураг талбай #${ev.args.originalSiteId}-д аль хэдийн бүртгэлтэй → татгалзав (${Date.now() - tCatch} мс)`);

  // 5. Дараагийн оролцогч: Байгаль орчны газар / банк нэг дэлгэцээс шийдвэр гаргана
  const ms = await c.milestones(1);
  console.log("\nТалбай #1 — шийдвэр гаргагчийн харах төлөв:");
  ms.forEach((m, i) => console.log(`  ${i + 1}. ${m.name.padEnd(26)} ${["—", "Хүлээгдэж буй", "Суллагдсан", "Буцаагдсан"][Number(m.status)]}  байцаагч:${m.inspectorOk ? "✔" : "·"} иргэд:${m.communityOk ? "✔" : "·"}${m.ndviX1000 ? "  NDVI " + Number(m.ndviX1000) / 1000 : ""}`));
  const s = await c.sites(1);
  console.log(`  Барьцаа: ${eth(s.deposit)}, суллагдсан ${eth(s.released)}, үлдэгдэл ${eth(s.deposit - s.released)}`);
  console.log(`\nНийт хугацаа: ${Date.now() - t0} мс (${network.name} сүлжээ)`);
}
main().catch((e) => { console.error(e); process.exit(1); });
