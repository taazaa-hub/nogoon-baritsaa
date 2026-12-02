const { expect } = require("chai");
const { ethers } = require("hardhat");
const { time } = require("@nomicfoundation/hardhat-network-helpers");

const h = (s) => ethers.keccak256(ethers.toUtf8Bytes(s));
const NAMES = ["Техникийн нөхөн сэргээлт", "Биологийн нөхөн сэргээлт", "Хүлээн авах комисс"];
const SHARES = [3000, 3000, 4000];
const NDVI = [0, 200, 0];

async function setup() {
  const [company, inspector, community, fund, other] = await ethers.getSigners();
  const C = await ethers.getContractFactory("GreenCollateral");
  const c = await C.deploy();
  const deadline = (await time.latest()) + 365 * 24 * 3600;
  await c.connect(company).createSite("MV-017342", h("gobi-site-12ha"), inspector, community, fund, deadline, NAMES, SHARES, NDVI, {
    value: ethers.parseEther("10"),
  });
  return { c, company, inspector, community, fund, other, deadline };
}

describe("GreenCollateral (Ногоон барьцаа)", () => {
  it("барьцааг түгжиж, талбайг бүртгэнэ", async () => {
    const { c } = await setup();
    const s = await c.sites(1);
    expect(s.deposit).to.equal(ethers.parseEther("10"));
    expect((await c.milestones(1)).length).to.equal(3);
  });

  it("байцаагч + иргэд хоёулаа батлахад 30% компанид буцна", async () => {
    const { c, company, inspector, community } = await setup();
    await c.connect(company).submitEvidence(1, 0, h("akt-1.pdf"));
    await c.connect(inspector).inspectorApprove(1, 0, 0);
    expect((await c.milestones(1))[0].status).to.equal(1n); // зөвхөн нэг тал баталсан → Submitted хэвээр
    await expect(c.connect(community).communityApprove(1, 0)).to.changeEtherBalance(company, ethers.parseEther("3"));
    expect((await c.milestones(1))[0].status).to.equal(2n);
  });

  it("NDVI босгоос доош бол байцаагч батлах боломжгүй", async () => {
    const { c, company, inspector } = await setup();
    await c.connect(company).submitEvidence(1, 1, h("ndvi-photo.jpg"));
    await expect(c.connect(inspector).inspectorApprove(1, 1, 150)).to.be.revertedWithCustomError(c, "NdviTooLow");
    await expect(c.connect(inspector).inspectorApprove(1, 1, 270)).to.emit(c, "Approved");
  });

  it("нэг нотолгоог өөр талбайд дахин ашиглахыг илрүүлнэ", async () => {
    const { c, company, inspector, community, fund } = await setup();
    await c.connect(company).submitEvidence(1, 0, h("same-photo.jpg"));
    const deadline = (await time.latest()) + 1000;
    await c.connect(company).createSite("MV-020011", h("other-site"), inspector, community, fund, deadline, NAMES, SHARES, NDVI, {
      value: ethers.parseEther("5"),
    });
    await expect(c.connect(company).submitEvidence(2, 0, h("same-photo.jpg")))
      .to.emit(c, "DuplicateBlocked")
      .withArgs(2, 0, h("same-photo.jpg"), 1);
    expect((await c.milestones(2))[0].status).to.equal(3n); // Rejected
  });

  it("нэг газрыг хоёр лицензэд бүртгэхийг хориглоно", async () => {
    const { c, inspector, community, fund, other } = await setup();
    const deadline = (await time.latest()) + 1000;
    await expect(
      c.connect(other).createSite("MV-999", h("gobi-site-12ha"), inspector, community, fund, deadline, NAMES, SHARES, NDVI, { value: 1 })
    ).to.be.revertedWithCustomError(c, "AreaAlreadyRegistered");
  });

  it("зөвхөн эрхтэй хүн батлах, илгээх боломжтой", async () => {
    const { c, company, other } = await setup();
    await expect(c.connect(other).submitEvidence(1, 0, h("x"))).to.be.revertedWithCustomError(c, "NotRole");
    await c.connect(company).submitEvidence(1, 0, h("x"));
    await expect(c.connect(other).inspectorApprove(1, 0, 0)).to.be.revertedWithCustomError(c, "NotRole");
  });

  it("буцаагдсан нотолгоог шинээр илгээж болно", async () => {
    const { c, company, inspector } = await setup();
    await c.connect(company).submitEvidence(1, 0, h("bad"));
    await c.connect(inspector).reject(1, 0, "Хөрс тавиагүй");
    await expect(c.connect(company).submitEvidence(1, 0, h("good"))).to.emit(c, "EvidenceSubmitted");
  });

  it("хугацаа дуусвал үлдэгдэл орон нутгийн санд шилжинэ", async () => {
    const { c, company, inspector, community, fund, deadline } = await setup();
    await c.connect(company).submitEvidence(1, 0, h("akt"));
    await c.connect(inspector).inspectorApprove(1, 0, 0);
    await c.connect(community).communityApprove(1, 0);
    await expect(c.forfeit(1)).to.be.revertedWithCustomError(c, "TooEarly");
    await time.increaseTo(deadline + 1);
    await expect(c.forfeit(1)).to.changeEtherBalance(fund, ethers.parseEther("7"));
  });

  it("бүх үе шат батлагдвал барьцаа бүтэн буцаж, хаагдана", async () => {
    const { c, company, inspector, community } = await setup();
    for (const [i, nd] of [[0, 0], [1, 270], [2, 0]]) {
      await c.connect(company).submitEvidence(1, i, h("ev" + i));
      await c.connect(inspector).inspectorApprove(1, i, nd);
      await c.connect(community).communityApprove(1, i);
    }
    const s = await c.sites(1);
    expect(s.released).to.equal(ethers.parseEther("10"));
    expect(s.closed).to.equal(true);
  });
});
