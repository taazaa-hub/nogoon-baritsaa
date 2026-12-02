// Sepolia тест сүлжээнд байршуулах: SEPOLIA_RPC_URL=... PRIVATE_KEY=... npm run deploy
const { ethers } = require("hardhat");

async function main() {
  const C = await ethers.getContractFactory("GreenCollateral");
  const c = await C.deploy();
  await c.waitForDeployment();
  console.log("GreenCollateral:", await c.getAddress());
}
main().catch((e) => { console.error(e); process.exit(1); });
