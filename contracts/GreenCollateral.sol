// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title Ногоон барьцаа — уурхайн нөхөн сэргээлтийн барьцааны escrow
/// @notice Компани барьцаагаа түгжинэ. Нөхөн сэргээлтийн үе шат бүрийн нотолгоог
///         байцаагч болон иргэдийн төлөөлөл хоёулаа баталсан үед тухайн хэсэг компанид буцна.
///         Хугацаа дуусахад суллагдаагүй үлдэгдэл орон нутгийн санд шилжинэ.
///         Нэг нотолгоог (файлын hash) хоёр удаа ашиглах оролдлогыг гэрээ татгалзана.
contract GreenCollateral {
    enum Status { None, Submitted, Released, Rejected }

    struct Milestone {
        string name;          // "Техникийн нөхөн сэргээлт", "Биологийн нөхөн сэргээлт" ...
        uint16 shareBps;      // барьцааны хэдэн хувь (10000 = 100%)
        uint16 minNdviX1000;  // 0 бол NDVI шаардлагагүй; 200 = NDVI 0.20
        Status status;
        bytes32 evidenceHash; // акт, GPS зураг зэргийн SHA-256 (файл өөрөө гинжнээс гадуур)
        uint16 ndviX1000;     // байцаагчийн оруулсан хиймэл дагуулын NDVI (oracle)
        bool inspectorOk;
        bool communityOk;
        uint64 submittedAt;
        uint64 decidedAt;
    }

    struct Site {
        string licenseId;     // ашигт малтмалын лицензийн дугаар
        bytes32 areaHash;     // талбайн координатын (GeoJSON) hash
        address company;
        address inspector;    // Байгаль орчны хяналтын байцаагч
        address community;    // иргэдийн төлөөлөл / сумын засаг
        address localFund;    // орон нутгийн хөгжлийн сан
        uint256 deposit;
        uint256 released;
        uint64 deadline;
        bool closed;
    }

    uint256 public siteCount;
    mapping(uint256 => Site) public sites;
    mapping(uint256 => Milestone[]) internal _milestones;

    /// нотолгооны hash => түүнийг анх ашигласан талбай (1-с эхэлнэ; 0 = ашиглагдаагүй)
    mapping(bytes32 => uint256) public evidenceOwner;
    /// талбайн координатын hash => бүртгэгдсэн эсэх (нэг газрыг хоёр лицензэд бүртгэхгүй)
    mapping(bytes32 => bool) public areaRegistered;

    event SiteCreated(uint256 indexed siteId, string licenseId, address indexed company, uint256 deposit);
    event EvidenceSubmitted(uint256 indexed siteId, uint256 indexed idx, bytes32 evidenceHash);
    event DuplicateBlocked(uint256 indexed siteId, uint256 indexed idx, bytes32 evidenceHash, uint256 originalSiteId);
    event Approved(uint256 indexed siteId, uint256 indexed idx, address indexed by);
    event Rejected(uint256 indexed siteId, uint256 indexed idx, address indexed by, string reason);
    event Released(uint256 indexed siteId, uint256 indexed idx, uint256 amount);
    event Forfeited(uint256 indexed siteId, uint256 amount, address localFund);

    error NotRole();
    error BadInput();
    error DuplicateEvidence(uint256 originalSiteId);
    error AreaAlreadyRegistered();
    error WrongStatus();
    error NdviTooLow(uint16 got, uint16 required);
    error TooEarly();

    function createSite(
        string calldata licenseId,
        bytes32 areaHash,
        address inspector,
        address community,
        address localFund,
        uint64 deadline,
        string[] calldata names,
        uint16[] calldata sharesBps,
        uint16[] calldata minNdviX1000
    ) external payable returns (uint256 siteId) {
        if (msg.value == 0 || names.length == 0 || names.length != sharesBps.length || names.length != minNdviX1000.length) revert BadInput();
        if (deadline <= block.timestamp) revert BadInput();
        if (areaRegistered[areaHash]) revert AreaAlreadyRegistered();
        uint256 total;
        for (uint256 i; i < sharesBps.length; i++) total += sharesBps[i];
        if (total != 10000) revert BadInput();

        siteId = ++siteCount;
        areaRegistered[areaHash] = true;
        sites[siteId] = Site(licenseId, areaHash, msg.sender, inspector, community, localFund, msg.value, 0, deadline, false);
        for (uint256 i; i < names.length; i++) {
            _milestones[siteId].push(Milestone(names[i], sharesBps[i], minNdviX1000[i], Status.None, bytes32(0), 0, false, false, 0, 0));
        }
        emit SiteCreated(siteId, licenseId, msg.sender, msg.value);
    }

    /// @notice Компани үе шатны нотолгоогоо илгээнэ.
    ///         Давхар нотолгоо бол гүйлгээ буцаагдахгүй — DuplicateBlocked үйл явдал бичигдэж, үе шат Rejected болно,
    ///         ингэснээр луйврын оролдлого гинжин дээр үүрд үлдэнэ.
    function submitEvidence(uint256 siteId, uint256 idx, bytes32 evidenceHash) external returns (bool accepted) {
        Site storage s = sites[siteId];
        if (msg.sender != s.company) revert NotRole();
        if (s.closed || evidenceHash == bytes32(0)) revert BadInput();
        Milestone storage m = _milestones[siteId][idx];
        if (m.status == Status.Submitted || m.status == Status.Released) revert WrongStatus();

        uint256 original = evidenceOwner[evidenceHash];
        if (original != 0) {
            m.status = Status.Rejected;
            emit DuplicateBlocked(siteId, idx, evidenceHash, original);
            return false;
        }
        evidenceOwner[evidenceHash] = siteId;
        m.status = Status.Submitted;
        m.evidenceHash = evidenceHash;
        m.inspectorOk = false;
        m.communityOk = false;
        m.submittedAt = uint64(block.timestamp);
        emit EvidenceSubmitted(siteId, idx, evidenceHash);
        return true;
    }

    /// @notice Байцаагч батална. NDVI шаардлагатай үе шат бол хиймэл дагуулын утгыг хамт оруулна.
    function inspectorApprove(uint256 siteId, uint256 idx, uint16 ndviX1000) external {
        Site storage s = sites[siteId];
        if (msg.sender != s.inspector) revert NotRole();
        Milestone storage m = _milestones[siteId][idx];
        if (m.status != Status.Submitted) revert WrongStatus();
        if (m.minNdviX1000 > 0 && ndviX1000 < m.minNdviX1000) revert NdviTooLow(ndviX1000, m.minNdviX1000);
        m.ndviX1000 = ndviX1000;
        m.inspectorOk = true;
        emit Approved(siteId, idx, msg.sender);
        _tryRelease(siteId, idx);
    }

    /// @notice Иргэдийн төлөөлөл (QR-аар газар дээр нь очиж шалгасан) батална.
    function communityApprove(uint256 siteId, uint256 idx) external {
        Site storage s = sites[siteId];
        if (msg.sender != s.community) revert NotRole();
        Milestone storage m = _milestones[siteId][idx];
        if (m.status != Status.Submitted) revert WrongStatus();
        m.communityOk = true;
        emit Approved(siteId, idx, msg.sender);
        _tryRelease(siteId, idx);
    }

    /// @notice Байцаагч эсвэл иргэдийн төлөөлөл нотолгоог буцаана. Компани шинэ нотолгоогоор дахин илгээж болно.
    function reject(uint256 siteId, uint256 idx, string calldata reason) external {
        Site storage s = sites[siteId];
        if (msg.sender != s.inspector && msg.sender != s.community) revert NotRole();
        Milestone storage m = _milestones[siteId][idx];
        if (m.status != Status.Submitted) revert WrongStatus();
        m.status = Status.Rejected;
        m.decidedAt = uint64(block.timestamp);
        emit Rejected(siteId, idx, msg.sender, reason);
    }

    /// @notice Хугацаа дууссан бол хэн ч дуудаж болно: үлдэгдэл орон нутгийн санд очно.
    function forfeit(uint256 siteId) external {
        Site storage s = sites[siteId];
        if (s.closed || s.deposit == 0) revert BadInput();
        if (block.timestamp <= s.deadline) revert TooEarly();
        s.closed = true;
        uint256 rest = s.deposit - s.released;
        s.released = s.deposit;
        emit Forfeited(siteId, rest, s.localFund);
        (bool ok, ) = s.localFund.call{value: rest}("");
        require(ok, "transfer failed");
    }

    function _tryRelease(uint256 siteId, uint256 idx) internal {
        Milestone storage m = _milestones[siteId][idx];
        if (!(m.inspectorOk && m.communityOk)) return;
        Site storage s = sites[siteId];
        m.status = Status.Released;
        m.decidedAt = uint64(block.timestamp);
        uint256 amount = (s.deposit * m.shareBps) / 10000;
        if (s.released + amount > s.deposit) amount = s.deposit - s.released;
        s.released += amount;
        emit Released(siteId, idx, amount);
        (bool ok, ) = s.company.call{value: amount}("");
        require(ok, "transfer failed");
        if (s.released == s.deposit) s.closed = true;
    }

    function milestones(uint256 siteId) external view returns (Milestone[] memory) {
        return _milestones[siteId];
    }
}
