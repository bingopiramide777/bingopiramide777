# Contrato Inteligente BGP Corregido — Bingo Pirámide 777

Versión auditada y lista para compilar con `solc ^0.8.20` (compatible con `solc 0.8.26` en Polygon Mainnet).

## Correcciones aplicadas
1. **Suministro exacto (`totalSupply`):** Ya no se suma `totalSupply += amount` al reclamar recompensas, manteniendo la contabilidad ERC-20 cuadrada con el fondo inicial del contrato.
2. **Reinicio anual sin bloqueo:** `rewardFor` y `claimMiningReward` ahora reinician el contador anual **antes** de validar el cupo disponible, evitando que el contrato quede bloqueado al llegar el año 2.
3. **Halving seguro:** Se reemplaza `2 ** halvings` por desplazamiento binario (`base >> halvings`) con límite en 256 intervalos para evitar overflows futuros y ahorrar gas.
4. **Firmas no maleables:** `_recover` valida `v` (27 o 28), exige `s` en la mitad inferior de `secp256k1` y rechaza dirección cero.
5. **Modelo híbrido Bingo Pirámide 777:** Los pesos premian cartones jugados (`W_CARTONES = 5`), anfitriones de sala (`W_ANFITRION = 8`), racha verificada (`W_RACHA = 2`), bingos cantados (`W_BINGOS = 10`) y bonificación por uso de USDT/cripto (`W_CRIPTO_BONUS = 3`).
6. **Seguridad operativa:** Traspaso de propiedad en dos pasos (`transferOwnership` + `acceptOwnership`) y función `rescueERC20` para recuperar tokens ajenos enviados por error sin tocar el fondo BGP.

## Código Solidity (`bingopiramide777.sol`)

```solidity
// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/// @title bingopiramide777 (BGP) - ERC-20 con recompensas firmadas por oráculo (Polygon)
/// @notice Token propio de Bingo Pirámide 777 para el modelo híbrido (Cripto prioritario + Pago Móvil).
///         Paga recompensas desde su propio fondo y exige firma ECDSA del oráculo (reportSigner)
///         sobre un vale con caducidad y protección anti-replay.
contract bingopiramide777 {
    string public constant name = "BGP777";
    string public constant symbol = "BGP777";
    uint8 public constant decimals = 18;
    uint256 public totalSupply;

    mapping(address => uint256) public balanceOf;
    mapping(address => mapping(address => uint256)) public allowance;

    // --- Recompensas y minería del bingo ---
    address public owner;
    address public pendingOwner;
    address public reportSigner;
    bool public paused;

    uint256 public immutable initialSupply;
    uint256 public immutable halvingInterval; // segundos entre halvings
    uint256 public immutable rewardFactor;    // ej. 1e15 => 0.001 BGP por punto
    uint256 public immutable annualMintCap;   // tope de emisión por año
    uint256 public immutable maxPerClaim;     // tope por cobro
    uint256 public immutable cooldown;        // espera mínima entre cobros (seg)

    uint256 public startTime;      // base para el halving
    uint256 public yearStart;      // base para el tope anual
    uint256 public mintedThisYear; // ya emitido en el año actual

    mapping(bytes32 => bool) public usedReport;     // anti-replay
    mapping(address => uint256) public lastClaimAt; // espera entre cobros

    // Pesos de recompensa adaptados al modelo híbrido de Bingo Pirámide 777
    uint256 public constant W_CARTONES = 5;      // cartones comprados/jugados
    uint256 public constant W_ANFITRION = 8;     // actividad como anfitrión de sala (10% comisión)
    uint256 public constant W_RACHA = 2;         // racha / jugador verificado
    uint256 public constant W_BINGOS = 10;       // bingos y líneas cantadas válidas
    uint256 public constant W_CRIPTO_BONUS = 3;  // bono por recarga/juego en USDT o cripto

    // Mitad inferior del orden de curva secp256k1 para rechazar firmas maleables
    uint256 private constant SECP256K1N_HALF =
        0x7FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF5D576E7357A4501DDFE92F46681B20A0;

    event Transfer(address indexed from, address indexed to, uint256 value);
    event Approval(address indexed owner, address indexed spender, uint256 value);
    event MiningReward(address indexed user, uint256 amount, bytes32 indexed reportHash);
    event OwnershipTransferStarted(address indexed currentOwner, address indexed pendingOwner);
    event OwnershipTransferred(address indexed from, address indexed to);
    event ReportSignerChanged(address indexed from, address indexed to);
    event Paused(bool value);
    event RescuedERC20(address indexed token, address indexed to, uint256 amount);

    constructor(
        address _reportSigner,
        uint256 _initialSupply,
        uint256 _halvingInterval,
        uint256 _rewardFactor,
        uint256 _annualMintCap
    ) {
        require(_reportSigner != address(0), "signer 0");
        require(_initialSupply > 0, "supply 0");
        require(_halvingInterval > 0, "halving 0");
        require(_rewardFactor > 0, "factor 0");
        require(_annualMintCap > 0, "cap 0");

        owner = msg.sender;
        reportSigner = _reportSigner;
        initialSupply = _initialSupply;
        halvingInterval = _halvingInterval;
        rewardFactor = _rewardFactor;
        annualMintCap = _annualMintCap;

        maxPerClaim = 1000 ether; // 1000 BGP por cobro
        cooldown = 1 hours;       // 1 hora entre cobros

        totalSupply = _initialSupply;
        balanceOf[address(this)] = _initialSupply; // fondo de recompensas dentro del contrato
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
        if (a != type(uint256).max) {
            require(a >= value, "allowance");
            allowance[from][msg.sender] = a - value;
        }
        _transfer(from, to, value);
        return true;
    }

    function _transfer(address from, address to, uint256 value) internal {
        require(to != address(0), "to 0");
        require(balanceOf[from] >= value, "saldo");
        unchecked {
            balanceOf[from] -= value;
            balanceOf[to] += value;
        }
        emit Transfer(from, to, value);
    }

    // --- Vistas de recompensas ---
    function rewardPool() external view returns (uint256) {
        return balanceOf[address(this)];
    }

    function currentMintedThisYear() public view returns (uint256) {
        if (block.timestamp >= yearStart + 365 days) {
            return 0;
        }
        return mintedThisYear;
    }

    /// @notice Importe que el contrato pagaría por esas unidades (con halving seguro y tope anual).
    function rewardFor(
        uint256 cartonesUnits,
        uint256 anfitrionUnits,
        uint256 rachaUnits,
        uint256 bingosUnits,
        uint256 criptoBonusUnits
    ) public view returns (uint256) {
        uint256 score = cartonesUnits * W_CARTONES
            + anfitrionUnits * W_ANFITRION
            + rachaUnits * W_RACHA
            + bingosUnits * W_BINGOS
            + criptoBonusUnits * W_CRIPTO_BONUS;

        uint256 base = score * rewardFactor;

        // Halving seguro mediante desplazamiento binario (evita overflow en 2 ** halvings)
        uint256 halvings = (block.timestamp - startTime) / halvingInterval;
        if (halvings >= 256) {
            base = 0;
        } else if (halvings > 0) {
            base = base >> halvings;
        }

        if (base > maxPerClaim) {
            base = maxPerClaim;
        }

        uint256 emitido = currentMintedThisYear();
        uint256 restante = annualMintCap > emitido ? (annualMintCap - emitido) : 0;
        if (base > restante) {
            base = restante;
        }

        uint256 pool = balanceOf[address(this)];
        if (base > pool) {
            base = pool;
        }

        return base;
    }

    function _digest(
        address user,
        bytes32 reportHash,
        uint256 cartonesUnits,
        uint256 anfitrionUnits,
        uint256 rachaUnits,
        uint256 bingosUnits,
        uint256 criptoBonusUnits,
        uint256 deadline
    ) internal view returns (bytes32) {
        return keccak256(
            abi.encode(
                block.chainid,
                address(this),
                user,
                reportHash,
                cartonesUnits,
                anfitrionUnits,
                rachaUnits,
                bingosUnits,
                criptoBonusUnits,
                deadline
            )
        );
    }

    /// @notice Reclama una recompensa BGP contra un vale firmado por el oráculo.
    function claimMiningReward(
        bytes32 reportHash,
        uint256 cartonesUnits,
        uint256 anfitrionUnits,
        uint256 rachaUnits,
        uint256 bingosUnits,
        uint256 criptoBonusUnits,
        uint256 deadline,
        bytes calldata signature
    ) external {
        require(!paused, "pausa");
        require(block.timestamp <= deadline, "caducado");
        require(!usedReport[reportHash], "repetido");
        require(block.timestamp >= lastClaimAt[msg.sender] + cooldown, "espera");

        bytes32 digest = _digest(
            msg.sender,
            reportHash,
            cartonesUnits,
            anfitrionUnits,
            rachaUnits,
            bingosUnits,
            criptoBonusUnits,
            deadline
        );
        address signer = _recover(digest, signature);
        require(signer != address(0) && signer == reportSigner, "firma");

        // Reinicia el año ANTES de descontar del tope anual
        if (block.timestamp >= yearStart + 365 days) {
            yearStart = block.timestamp;
            mintedThisYear = 0;
        }

        uint256 amount = rewardFor(
            cartonesUnits,
            anfitrionUnits,
            rachaUnits,
            bingosUnits,
            criptoBonusUnits
        );
        require(amount > 0, "sin cupo");
        require(balanceOf[address(this)] >= amount, "fondo");

        usedReport[reportHash] = true;
        lastClaimAt[msg.sender] = block.timestamp;
        mintedThisYear += amount;

        // Transfiere desde el fondo del contrato sin inflar totalSupply
        balanceOf[address(this)] -= amount;
        balanceOf[msg.sender] += amount;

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
        if (v < 27) v += 27;
        require(v == 27 || v == 28, "v invalido");
        require(uint256(s) <= SECP256K1N_HALF, "s maleable");

        address recovered = ecrecover(digest, v, r, s);
        require(recovered != address(0), "firma 0");
        return recovered;
    }

    // --- Administración (dueño en dos pasos) ---
    modifier onlyOwner() {
        require(msg.sender == owner, "owner");
        _;
    }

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
        pendingOwner = nuevo;
        emit OwnershipTransferStarted(owner, nuevo);
    }

    function acceptOwnership() external {
        require(msg.sender == pendingOwner, "no pendiente");
        emit OwnershipTransferred(owner, msg.sender);
        owner = msg.sender;
        pendingOwner = address(0);
    }

    /// @notice Permite rescatar otros tokens (ej. USDT) enviados por error al contrato, sin tocar el fondo BGP.
    function rescueERC20(address token, address to, uint256 amount) external onlyOwner {
        require(token != address(this), "no fondo BGP");
        require(to != address(0), "to 0");
        (bool ok, bytes memory data) = token.call(
            abi.encodeWithSignature("transfer(address,uint256)", to, amount)
        );
        require(ok && (data.length == 0 || abi.decode(data, (bool))), "rescate fallo");
        emit RescuedERC20(token, to, amount);
    }
}
```
