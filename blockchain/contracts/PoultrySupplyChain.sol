// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

/**
 * @title PoultrySupplyChain
 * @dev Manages poultry batch tracking, insurance claims, and supply chain events
 */
contract PoultrySupplyChain {
    
    address public owner;
    uint256 public batchCounter;
    uint256 public claimCounter;
    
    enum BatchStatus { HATCHED, GROWING, READY, SHIPPED, DELIVERED }
    enum ClaimStatus { PENDING, APPROVED, REJECTED, SETTLED }
    
    struct Batch {
        uint256 batchId;
        string batchNumber;
        address farmOwner;
        uint256 quantity;
        uint256 hatchDate;
        BatchStatus status;
        string feedType;
        bool diseaseDetected;
        uint256 credibilityScore;
    }
    
    struct SupplyChainEvent {
        uint256 eventId;
        uint256 batchId;
        string eventType; // HATCH, FEED_UPDATE, HEALTH_CHECK, TRANSPORT, DELIVERY
        string location;
        string metadata;
        uint256 timestamp;
    }
    
    struct InsuranceClaim {
        uint256 claimId;
        uint256 batchId;
        address farmOwner;
        string claimType; // DISEASE, MORTALITY, NATURAL_DISASTER
        uint256 claimedAmount;
        uint256 affectedQuantity;
        ClaimStatus status;
        uint256 filedDate;
        uint256 settledDate;
    }
    
    struct Order {
        uint256 orderId;
        uint256 batchId;
        address consumer;
        uint256 quantity;
        uint256 orderDate;
        bool fulfilled;
    }
    
    // Mappings
    mapping(uint256 => Batch) public batches;
    mapping(uint256 => SupplyChainEvent[]) public batchEvents;
    mapping(uint256 => InsuranceClaim) public claims;
    mapping(address => uint256[]) public farmBatches;
    mapping(uint256 => Order[]) public batchOrders;
    
    // Events
    event BatchRegistered(uint256 indexed batchId, string batchNumber, address indexed farmOwner, uint256 quantity);
    event BatchStatusUpdated(uint256 indexed batchId, BatchStatus newStatus);
    event EventRecorded(uint256 indexed batchId, string eventType, uint256 timestamp);
    event DiseaseDetected(uint256 indexed batchId, address indexed farmOwner, uint256 affectedQuantity);
    event InsuranceClaimFiled(uint256 indexed claimId, uint256 indexed batchId, string claimType, uint256 amount);
    event ClaimApproved(uint256 indexed claimId, uint256 settledAmount);
    event OrderPlaced(uint256 indexed orderId, uint256 indexed batchId, address indexed consumer, uint256 quantity);
    event SupplyRerouted(uint256 indexed originalBatchId, uint256 indexed newBatchId, uint256 quantity);
    
    modifier onlyOwner() {
        require(msg.sender == owner, "Only owner can call this");
        _;
    }
    
    modifier onlyFarmOwner(uint256 _batchId) {
        require(batches[_batchId].farmOwner == msg.sender, "Only batch owner can call this");
        _;
    }
    
    constructor() {
        owner = msg.sender;
        batchCounter = 0;
        claimCounter = 0;
    }
    
    /**
     * @dev Register a new poultry batch
     */
    function registerBatch(
        string memory _batchNumber,
        uint256 _quantity,
        string memory _feedType
    ) public returns (uint256) {
        batchCounter++;
        
        batches[batchCounter] = Batch({
            batchId: batchCounter,
            batchNumber: _batchNumber,
            farmOwner: msg.sender,
            quantity: _quantity,
            hatchDate: block.timestamp,
            status: BatchStatus.HATCHED,
            feedType: _feedType,
            diseaseDetected: false,
            credibilityScore: 100
        });
        
        farmBatches[msg.sender].push(batchCounter);
        
        // Record initial event
        _recordEvent(batchCounter, "BATCH_REGISTERED", "Farm Origin", "Initial batch creation");
        
        emit BatchRegistered(batchCounter, _batchNumber, msg.sender, _quantity);
        
        return batchCounter;
    }
    
    /**
     * @dev Update batch status through lifecycle
     */
    function updateBatchStatus(uint256 _batchId, BatchStatus _newStatus) 
        public 
        onlyFarmOwner(_batchId) 
    {
        batches[_batchId].status = _newStatus;
        
        string memory eventType;
        if (_newStatus == BatchStatus.GROWING) eventType = "GROWTH_STAGE";
        else if (_newStatus == BatchStatus.READY) eventType = "READY_FOR_MARKET";
        else if (_newStatus == BatchStatus.SHIPPED) eventType = "SHIPPED";
        else if (_newStatus == BatchStatus.DELIVERED) eventType = "DELIVERED";
        
        _recordEvent(_batchId, eventType, "Supply Chain", "Status updated");
        
        emit BatchStatusUpdated(_batchId, _newStatus);
    }
    
    /**
     * @dev Record supply chain event
     */
    function recordEvent(
        uint256 _batchId,
        string memory _eventType,
        string memory _location,
        string memory _metadata
    ) public onlyFarmOwner(_batchId) {
        _recordEvent(_batchId, _eventType, _location, _metadata);
    }
    
    function _recordEvent(
        uint256 _batchId,
        string memory _eventType,
        string memory _location,
        string memory _metadata
    ) internal {
        SupplyChainEvent memory newEvent = SupplyChainEvent({
            eventId: batchEvents[_batchId].length,
            batchId: _batchId,
            eventType: _eventType,
            location: _location,
            metadata: _metadata,
            timestamp: block.timestamp
        });
        
        batchEvents[_batchId].push(newEvent);
        
        emit EventRecorded(_batchId, _eventType, block.timestamp);
    }
    
    /**
     * @dev Report disease outbreak (triggers insurance process)
     */
    function reportDisease(uint256 _batchId, uint256 _affectedQuantity) 
        public 
        onlyFarmOwner(_batchId) 
    {
        require(!batches[_batchId].diseaseDetected, "Disease already reported");
        
        batches[_batchId].diseaseDetected = true;
        batches[_batchId].credibilityScore -= 10; // Impact credibility
        
        _recordEvent(_batchId, "DISEASE_DETECTED", "Farm", "Disease outbreak reported");
        
        emit DiseaseDetected(_batchId, msg.sender, _affectedQuantity);
        
        // Auto-file insurance claim
        _fileInsuranceClaim(_batchId, "DISEASE", _affectedQuantity);
    }
    
    /**
     * @dev File insurance claim
     */
    function fileInsuranceClaim(
        uint256 _batchId,
        string memory _claimType,
        uint256 _affectedQuantity
    ) public onlyFarmOwner(_batchId) returns (uint256) {
        return _fileInsuranceClaim(_batchId, _claimType, _affectedQuantity);
    }
    
    function _fileInsuranceClaim(
        uint256 _batchId,
        string memory _claimType,
        uint256 _affectedQuantity
    ) internal returns (uint256) {
        claimCounter++;
        
        // Simple claim calculation: $10 per affected bird
        uint256 claimedAmount = _affectedQuantity * 10;
        
        claims[claimCounter] = InsuranceClaim({
            claimId: claimCounter,
            batchId: _batchId,
            farmOwner: msg.sender,
            claimType: _claimType,
            claimedAmount: claimedAmount,
            affectedQuantity: _affectedQuantity,
            status: ClaimStatus.PENDING,
            filedDate: block.timestamp,
            settledDate: 0
        });
        
        emit InsuranceClaimFiled(claimCounter, _batchId, _claimType, claimedAmount);
        
        return claimCounter;
    }
    
    /**
     * @dev Process auto-approval for valid claims (owner/oracle only)
     */
    function processInsuranceClaim(uint256 _claimId, bool _approve) 
        public 
        onlyOwner 
    {
        require(claims[_claimId].status == ClaimStatus.PENDING, "Claim already processed");
        
        if (_approve) {
            claims[_claimId].status = ClaimStatus.APPROVED;
            claims[_claimId].settledDate = block.timestamp;
            
            emit ClaimApproved(_claimId, claims[_claimId].claimedAmount);
            
            // In production: transfer funds from insurance pool
        } else {
            claims[_claimId].status = ClaimStatus.REJECTED;
        }
    }
    
    /**
     * @dev Place consumer order
     */
    function placeOrder(uint256 _batchId, uint256 _quantity) public returns (uint256) {
        require(batches[_batchId].quantity >= _quantity, "Insufficient stock");
        require(batches[_batchId].status == BatchStatus.READY, "Batch not ready");
        
        uint256 orderId = batchOrders[_batchId].length;
        
        Order memory newOrder = Order({
            orderId: orderId,
            batchId: _batchId,
            consumer: msg.sender,
            quantity: _quantity,
            orderDate: block.timestamp,
            fulfilled: false
        });
        
        batchOrders[_batchId].push(newOrder);
        batches[_batchId].quantity -= _quantity;
        
        _recordEvent(_batchId, "ORDER_PLACED", "Consumer", "Order placed");
        
        emit OrderPlaced(orderId, _batchId, msg.sender, _quantity);
        
        return orderId;
    }
    
    /**
     * @dev Reroute supply from disrupted batch to alternative batch
     */
    function rerouteSupply(
        uint256 _originalBatchId,
        uint256 _newBatchId,
        uint256 _quantity
    ) public onlyOwner {
        require(batches[_newBatchId].quantity >= _quantity, "Insufficient alternative stock");
        
        batches[_newBatchId].quantity -= _quantity;
        
        _recordEvent(_originalBatchId, "SUPPLY_REROUTED", "Alternative Farm", "Supply redirected");
        _recordEvent(_newBatchId, "SUPPLY_REROUTED", "Alternative Farm", "Stock reallocated");
        
        emit SupplyRerouted(_originalBatchId, _newBatchId, _quantity);
    }
    
    /**
     * @dev Get complete batch history (for traceability)
     */
    function getBatchHistory(uint256 _batchId) 
        public 
        view 
        returns (SupplyChainEvent[] memory) 
    {
        return batchEvents[_batchId];
    }
    
    /**
     * @dev Get batch details
     */
    function getBatch(uint256 _batchId) 
        public 
        view 
        returns (
            string memory batchNumber,
            address farmOwner,
            uint256 quantity,
            BatchStatus status,
            bool diseaseDetected,
            uint256 credibilityScore
        ) 
    {
        Batch memory batch = batches[_batchId];
        return (
            batch.batchNumber,
            batch.farmOwner,
            batch.quantity,
            batch.status,
            batch.diseaseDetected,
            batch.credibilityScore
        );
    }
    
    /**
     * @dev Get all batches for a farm
     */
    function getFarmBatches(address _farmOwner) 
        public 
        view 
        returns (uint256[] memory) 
    {
        return farmBatches[_farmOwner];
    }
    
    /**
     * @dev Get claim details
     */
    function getClaim(uint256 _claimId) 
        public 
        view 
        returns (
            uint256 batchId,
            address farmOwner,
            string memory claimType,
            uint256 claimedAmount,
            ClaimStatus status
        ) 
    {
        InsuranceClaim memory claim = claims[_claimId];
        return (
            claim.batchId,
            claim.farmOwner,
            claim.claimType,
            claim.claimedAmount,
            claim.status
        );
    }
}