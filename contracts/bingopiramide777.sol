// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/// @title bingopiramide777 (BGP) - ERC-20 con recompensa de mineria firmada por oraculo
/// @notice Token propio de Bingo Piramide 777 en Polygon (BGP).
///         de su propio fondo y NUNCA confia en las unidades que manda el cliente:
///         exige una firma ECDSA del oraculo (reportSigner) sobre un vale con caducidad.
contract bingopiramide777 {
    string public constant name = "bingopiramide777";
    string public constant symbol = "BGP";
    uint8 public constant decimals = 18;

    uint256 public totalSupply;
    mapping(address => uint256) public balanceOf;
    mapping(address => mapping(address => uint256)) public allowance;

    // --- minería ---
    address public owner;
    address public reportSigner;
    bool public paused;

    uint256 public immutable initialSupply;
    uint256 public immutable halvingInterval; // segundos entre halvings
    uint256 public immutable rewardFactor;     // 1e15 => 0.001 BGP por punto
    uint256 public immutable annualMintCap;    // tope de emisión por año

    uint256 public immutable maxPerClaim;      // tope por cobro
    uint256 public immutable cooldown;         // espera minima entre cobros (seg)

    uint256 public startTime;      // base para el halving
    uint256 public yearStart;      // base para el tope anual
    uint256 public mintedThisYear; // ya emitido este año

    mapping(bytes32 => bool) public usedReport;      // anti-replay
    mapping(address => uint256) public lastClaimAt;  // espera entre cobros

    // Pesos de mineria (idénticos en contrato, backend y frontend)
    uint256 public constant W_RELAY = 5;
    uint256 public constant W_STORE = 8;
    uint256 public constant W_UPTIME = 1;
    uint256 public constant W_CALL = 10;
    uint256 public constant W_REPUTATION = 3;

    event Transfer(address indexed from, address indexed to, uint256 value);
    event Approval(address indexed owner, address indexed spender, uint256 value);
    event MiningReward(address indexed user, uint256 amount, bytes32 indexed reportHash);
    event OwnershipTransferred(address indexed from, address indexed to);
    event ReportSignerChanged(address indexed from, address indexed to);
    event Paused(bool value);

    constructor(
        address _reportSigner,
        uint256 _initialSupply,
        uint256 _halvingInterval,
        uint256 _rewardFactor,
        uint256 _annualMintCap
    ) {
        require(_reportSigner != address(0), "signer 0");
        require(_halvingInterval > 0, "halving 0");
        require(_rewardFactor > 0, "factor 0");
        require(_annualMintCap > 0, "cap 0");

        owner = msg.sender;
        reportSigner = _reportSigner;
        initialSupply = _initialSupply;
        halvingInterval = _halvingInterval;
        rewardFactor = _rewardFactor;
        annualMintCap = _annualMintCap;

        // Topes de seguridad fijos (ajustables editando y redesplegando).
        maxPerClaim = 1000 ether;   // 1000 BGP por cobro
        cooldown = 1 hours;         // 1 hora entre cobros

        totalSupply = _initialSupply;
        balanceOf[address(this)] = _initialSupply; // fondo de mineria del propio contrato
        startTime = block.timestamp;
        yearStart = block.timestamp;

        emit Transfer(address(0), address(this), _initialSupply);
        emit OwnershipTransferred(address(0), msg.sender);
        emit ReportSignerChanged(address(0), _reportSigner);
    }

    // --- ERC-20 ---
    function transfer(address to, uint256 value) external returns (bool) {
        _transfer(msg.sender, to, value);
        return true;
    }
    function approve(address spender, uint256 value) external returns (bool) {
        allowance[msg.sender][spender] = value;
        emit Approval(msg.sender, spender, value);
        return true;
    }
    function transferFrom(address from, address to, uint256 value) external returns (bool) {
        uint256 a = allowance[from][msg.sender];
        if (a != type(uint256).max) allowance[from][msg.sender] = a - value;
        _transfer(from, to, value);
        return true;
    }
    function _transfer(address from, address to, uint256 value) internal {
        require(to != address(0), "to 0");
        require(balanceOf[from] >= value, "saldo");
        balanceOf[from] -= value;
        balanceOf[to] += value;
        emit Transfer(from, to, value);
    }

    // --- vistas de mineria ---
    function rewardPool() external view returns (uint256) {
        return balanceOf[address(this)];
    }

    /// @notice Importe que el contrato pagaria por esas unidades (con halving y tope anual).
    function rewardFor(
        uint256 relayUnits, uint256 storeUnits, uint256 uptimeUnits,
        uint256 callUnits, uint256 reputationUnits
    ) public view returns (uint256) {
        uint256 score = relayUnits * W_RELAY + storeUnits * W_STORE + uptimeUnits * W_UPTIME
                      + callUnits * W_CALL + reputationUnits * W_REPUTATION;
        uint256 base = score * rewardFactor;

        // Halving: se divide por 2 por cada intervalo transcurrido desde startTime.
        uint256 halvings = (block.timestamp - startTime) / halvingInterval;
        if (halvings > 0) base = base / (2 ** halvings);

        // Tope por cobro.
        if (base > maxPerClaim) base = maxPerClaim;

        // Tope anual de emisión.
        uint256 restante = annualMintCap - mintedThisYear;
        if (base > restante) base = restante;

        return base;
    }

    function _digest(
        address user, bytes32 reportHash,
        uint256 relayUnits, uint256 storeUnits, uint256 uptimeUnits,
        uint256 callUnits, uint256 reputationUnits, uint256 deadline
    ) internal view returns (bytes32) {
        return keccak256(abi.encode(
            block.chainid, address(this), user, reportHash,
            relayUnits, storeUnits, uptimeUnits, callUnits, reputationUnits, deadline
        ));
    }

    /// @notice Reclama una recompensa de mineria contra un vale firmado por el oraculo.
    function claimMiningReward(
        bytes32 reportHash,
        uint256 relayUnits, uint256 storeUnits, uint256 uptimeUnits,
        uint256 callUnits, uint256 reputationUnits,
        uint256 deadline, bytes calldata signature
    ) external {
        require(!paused, "pausa");
        require(block.timestamp <= deadline, "caducado");
        require(!usedReport[reportHash], "repetido");
        require(block.timestamp >= lastClaimAt[msg.sender] + cooldown, "espera");

        bytes32 digest = _digest(msg.sender, reportHash, relayUnits, storeUnits,
                                  uptimeUnits, callUnits, reputationUnits, deadline);
        address signer = _recover(digest, signature);
        require(signer == reportSigner, "firma");

        uint256 amount = rewardFor(relayUnits, storeUnits, uptimeUnits, callUnits, reputationUnits);
        require(amount > 0, "sin cupo");

        usedReport[reportHash] = true;
        lastClaimAt[msg.sender] = block.timestamp;

        // Actualiza el tope anual (reinicio al cumplir el año).
        if (block.timestamp >= yearStart + 365 days) {
            yearStart = block.timestamp;
            mintedThisYear = 0;
        }
        mintedThisYear += amount;

        require(balanceOf[address(this)] >= amount, "fondo");
        balanceOf[address(this)] -= amount;
        balanceOf[msg.sender] += amount;
        totalSupply += amount;

        emit Transfer(address(this), msg.sender, amount);
        emit MiningReward(msg.sender, amount, reportHash);
    }

    function _recover(bytes32 digest, bytes calldata signature) internal pure returns (address) {
        require(signature.length == 65, "firma 65");
        bytes32 r;
        bytes32 s;
        uint8 v;
        assembly {
            r := calldataload(signature.offset)
            s := calldataload(add(signature.offset, 32))
            v := byte(0, calldataload(add(signature.offset, 64)))
        }
        // Acepta v=27/28 y v=0/1.
        if (v < 27) v += 27;
        return ecrecover(digest, v, r, s);
    }

    // --- administración (el dueño es TU MetaMask) ---
    modifier onlyOwner() { require(msg.sender == owner, "owner"); _; }

    function setReportSigner(address nuevo) external onlyOwner {
        require(nuevo != address(0), "signer 0");
        emit ReportSignerChanged(reportSigner, nuevo);
        reportSigner = nuevo;
    }
    function setPaused(bool value) external onlyOwner {
        paused = value;
        emit Paused(value);
    }
    function transferOwnership(address nuevo) external onlyOwner {
        require(nuevo != address(0), "owner 0");
        emit OwnershipTransferred(owner, nuevo);
        owner = nuevo;
    }
}