"""
Web3 Integration for Poultry Supply Chain Smart Contract
blockchain/web3_client.py
"""

import json
import os
from web3 import Web3
from web3.middleware import geth_poa_middleware
from django.conf import settings
from typing import Dict, List, Optional, Tuple
import logging

logger = logging.getLogger(__name__)


class BlockchainClient:
    """
    Handles all interactions with the Ethereum/Polygon blockchain
    and the PoultrySupplyChain smart contract
    """
    
    def __init__(self):
        # Connect to blockchain network
        self.w3 = Web3(Web3.HTTPProvider(settings.BLOCKCHAIN_NETWORK_URL))
        
        # Add PoA middleware for networks like Polygon
        self.w3.middleware_onion.inject(geth_poa_middleware, layer=0)
        
        # Load contract ABI
        abi_path = os.path.join(settings.BASE_DIR, 'blockchain', 'abi', 'PoultrySupplyChain.json')
        with open(abi_path, 'r') as f:
            contract_data = json.load(f)
            self.contract_abi = contract_data['abi']
        
        # Initialize contract
        self.contract_address = settings.CONTRACT_ADDRESS
        self.contract = self.w3.eth.contract(
            address=self.contract_address,
            abi=self.contract_abi
        )
        
        # Account for transactions
        self.account = settings.BLOCKCHAIN_ACCOUNT_ADDRESS
        self.private_key = settings.BLOCKCHAIN_PRIVATE_KEY
        
        # Verify connection
        if not self.w3.is_connected():
            raise Exception("Failed to connect to blockchain network")
        
        logger.info(f"Connected to blockchain at {settings.BLOCKCHAIN_NETWORK_URL}")
        logger.info(f"Contract address: {self.contract_address}")
    
    def _build_transaction(self, function_call):
        """Build and sign a transaction"""
        nonce = self.w3.eth.get_transaction_count(self.account)
        
        # Build transaction
        transaction = function_call.build_transaction({
            'from': self.account,
            'nonce': nonce,
            'gas': 2000000,
            'gasPrice': self.w3.eth.gas_price,
        })
        
        # Sign transaction
        signed_txn = self.w3.eth.account.sign_transaction(transaction, self.private_key)
        
        return signed_txn
    
    def _send_transaction(self, signed_txn) -> str:
        """Send transaction and wait for receipt"""
        # Send transaction
        tx_hash = self.w3.eth.send_raw_transaction(signed_txn.rawTransaction)
        
        # Wait for transaction receipt
        tx_receipt = self.w3.eth.wait_for_transaction_receipt(tx_hash)
        
        if tx_receipt['status'] == 1:
            logger.info(f"Transaction successful: {tx_hash.hex()}")
            return tx_hash.hex()
        else:
            logger.error(f"Transaction failed: {tx_hash.hex()}")
            raise Exception("Transaction failed on blockchain")
    
    # ============================================
    # BATCH MANAGEMENT
    # ============================================
    
    def register_batch(
        self, 
        batch_number: str, 
        quantity: int, 
        feed_type: str
    ) -> Tuple[int, str]:
        """
        Register a new batch on the blockchain
        Returns: (blockchain_batch_id, transaction_hash)
        """
        try:
            # Call smart contract function
            function_call = self.contract.functions.registerBatch(
                batch_number,
                quantity,
                feed_type
            )
            
            # Build and send transaction
            signed_txn = self._build_transaction(function_call)
            tx_hash = self._send_transaction(signed_txn)
            
            # Get transaction receipt to extract batch ID
            tx_receipt = self.w3.eth.get_transaction_receipt(tx_hash)
            
            # Parse BatchRegistered event to get batch ID
            batch_registered_event = self.contract.events.BatchRegistered().process_receipt(tx_receipt)
            blockchain_batch_id = batch_registered_event[0]['args']['batchId']
            
            logger.info(f"Batch {batch_number} registered with ID {blockchain_batch_id}")
            
            return blockchain_batch_id, tx_hash
            
        except Exception as e:
            logger.error(f"Error registering batch: {str(e)}")
            raise
    
    def update_batch_status(self, blockchain_batch_id: int, new_status: int) -> str:
        """
        Update batch status on blockchain
        Status mapping: 0=HATCHED, 1=GROWING, 2=READY, 3=SHIPPED, 4=DELIVERED
        Returns: transaction_hash
        """
        try:
            function_call = self.contract.functions.updateBatchStatus(
                blockchain_batch_id,
                new_status
            )
            
            signed_txn = self._build_transaction(function_call)
            tx_hash = self._send_transaction(signed_txn)
            
            logger.info(f"Batch {blockchain_batch_id} status updated to {new_status}")
            return tx_hash
            
        except Exception as e:
            logger.error(f"Error updating batch status: {str(e)}")
            raise
    
    def record_event(
        self,
        blockchain_batch_id: int,
        event_type: str,
        location: str,
        metadata: str
    ) -> str:
        """
        Record a supply chain event on blockchain
        Returns: transaction_hash
        """
        try:
            function_call = self.contract.functions.recordEvent(
                blockchain_batch_id,
                event_type,
                location,
                metadata
            )
            
            signed_txn = self._build_transaction(function_call)
            tx_hash = self._send_transaction(signed_txn)
            
            logger.info(f"Event recorded for batch {blockchain_batch_id}: {event_type}")
            return tx_hash
            
        except Exception as e:
            logger.error(f"Error recording event: {str(e)}")
            raise
    
    def get_batch_history(self, blockchain_batch_id: int) -> List[Dict]:
        """
        Get complete history of a batch from blockchain
        Returns: List of supply chain events
        """
        try:
            events = self.contract.functions.getBatchHistory(blockchain_batch_id).call()
            
            # Convert to readable format
            history = []
            for event in events:
                history.append({
                    'event_id': event[0],
                    'batch_id': event[1],
                    'event_type': event[2],
                    'location': event[3],
                    'metadata': event[4],
                    'timestamp': event[5]
                })
            
            return history
            
        except Exception as e:
            logger.error(f"Error fetching batch history: {str(e)}")
            raise
    
    def get_batch_details(self, blockchain_batch_id: int) -> Dict:
        """
        Get batch details from blockchain
        Returns: Batch information dictionary
        """
        try:
            batch_data = self.contract.functions.getBatch(blockchain_batch_id).call()
            
            return {
                'batch_number': batch_data[0],
                'farm_owner': batch_data[1],
                'quantity': batch_data[2],
                'status': batch_data[3],
                'disease_detected': batch_data[4],
                'credibility_score': batch_data[5]
            }
            
        except Exception as e:
            logger.error(f"Error fetching batch details: {str(e)}")
            raise
    
    # ============================================
    # DISEASE & INSURANCE
    # ============================================
    
    def report_disease(
        self,
        blockchain_batch_id: int,
        affected_quantity: int
    ) -> Tuple[int, str]:
        """
        Report disease outbreak and trigger auto insurance claim
        Returns: (claim_id, transaction_hash)
        """
        try:
            function_call = self.contract.functions.reportDisease(
                blockchain_batch_id,
                affected_quantity
            )
            
            signed_txn = self._build_transaction(function_call)
            tx_hash = self._send_transaction(signed_txn)
            
            # Get transaction receipt to extract claim ID
            tx_receipt = self.w3.eth.get_transaction_receipt(tx_hash)
            
            # Parse InsuranceClaimFiled event
            claim_filed_event = self.contract.events.InsuranceClaimFiled().process_receipt(tx_receipt)
            claim_id = claim_filed_event[0]['args']['claimId']
            
            logger.info(f"Disease reported for batch {blockchain_batch_id}, claim ID: {claim_id}")
            
            return claim_id, tx_hash
            
        except Exception as e:
            logger.error(f"Error reporting disease: {str(e)}")
            raise
    
    def file_insurance_claim(
        self,
        blockchain_batch_id: int,
        claim_type: str,
        affected_quantity: int
    ) -> Tuple[int, str]:
        """
        Manually file insurance claim
        Returns: (claim_id, transaction_hash)
        """
        try:
            function_call = self.contract.functions.fileInsuranceClaim(
                blockchain_batch_id,
                claim_type,
                affected_quantity
            )
            
            signed_txn = self._build_transaction(function_call)
            tx_hash = self._send_transaction(signed_txn)
            
            # Extract claim ID from event
            tx_receipt = self.w3.eth.get_transaction_receipt(tx_hash)
            claim_filed_event = self.contract.events.InsuranceClaimFiled().process_receipt(tx_receipt)
            claim_id = claim_filed_event[0]['args']['claimId']
            
            logger.info(f"Insurance claim filed: {claim_id}")
            
            return claim_id, tx_hash
            
        except Exception as e:
            logger.error(f"Error filing insurance claim: {str(e)}")
            raise
    
    def process_insurance_claim(self, claim_id: int, approve: bool) -> str:
        """
        Process insurance claim (admin only)
        Returns: transaction_hash
        """
        try:
            function_call = self.contract.functions.processInsuranceClaim(
                claim_id,
                approve
            )
            
            signed_txn = self._build_transaction(function_call)
            tx_hash = self._send_transaction(signed_txn)
            
            status = "approved" if approve else "rejected"
            logger.info(f"Claim {claim_id} {status}")
            
            return tx_hash
            
        except Exception as e:
            logger.error(f"Error processing claim: {str(e)}")
            raise
    
    def get_claim_details(self, claim_id: int) -> Dict:
        """
        Get insurance claim details from blockchain
        Returns: Claim information dictionary
        """
        try:
            claim_data = self.contract.functions.getClaim(claim_id).call()
            
            return {
                'batch_id': claim_data[0],
                'farm_owner': claim_data[1],
                'claim_type': claim_data[2],
                'claimed_amount': claim_data[3],
                'status': claim_data[4]
            }
            
        except Exception as e:
            logger.error(f"Error fetching claim details: {str(e)}")
            raise
    
    # ============================================
    # ORDER MANAGEMENT
    # ============================================
    
    def place_order(
        self,
        blockchain_batch_id: int,
        quantity: int
    ) -> Tuple[int, str]:
        """
        Place consumer order on blockchain
        Returns: (order_id, transaction_hash)
        """
        try:
            function_call = self.contract.functions.placeOrder(
                blockchain_batch_id,
                quantity
            )
            
            signed_txn = self._build_transaction(function_call)
            tx_hash = self._send_transaction(signed_txn)
            
            # Extract order ID from event
            tx_receipt = self.w3.eth.get_transaction_receipt(tx_hash)
            order_placed_event = self.contract.events.OrderPlaced().process_receipt(tx_receipt)
            order_id = order_placed_event[0]['args']['orderId']
            
            logger.info(f"Order placed: {order_id} for batch {blockchain_batch_id}")
            
            return order_id, tx_hash
            
        except Exception as e:
            logger.error(f"Error placing order: {str(e)}")
            raise
    
    # ============================================
    # SUPPLY REROUTING
    # ============================================
    
    def reroute_supply(
        self,
        original_batch_id: int,
        new_batch_id: int,
        quantity: int
    ) -> str:
        """
        Reroute supply from disrupted batch to alternative batch
        Returns: transaction_hash
        """
        try:
            function_call = self.contract.functions.rerouteSupply(
                original_batch_id,
                new_batch_id,
                quantity
            )
            
            signed_txn = self._build_transaction(function_call)
            tx_hash = self._send_transaction(signed_txn)
            
            logger.info(f"Supply rerouted from batch {original_batch_id} to {new_batch_id}")
            
            return tx_hash
            
        except Exception as e:
            logger.error(f"Error rerouting supply: {str(e)}")
            raise
    
    # ============================================
    # UTILITY METHODS
    # ============================================
    
    def get_farm_batches(self, farm_owner_address: str) -> List[int]:
        """
        Get all batch IDs for a farm owner
        Returns: List of batch IDs
        """
        try:
            batch_ids = self.contract.functions.getFarmBatches(farm_owner_address).call()
            return batch_ids
            
        except Exception as e:
            logger.error(f"Error fetching farm batches: {str(e)}")
            raise
    
    def verify_transaction(self, tx_hash: str) -> bool:
        """
        Verify if a transaction was successful
        Returns: True if successful, False otherwise
        """
        try:
            tx_receipt = self.w3.eth.get_transaction_receipt(tx_hash)
            return tx_receipt['status'] == 1
            
        except Exception as e:
            logger.error(f"Error verifying transaction: {str(e)}")
            return False
    
    def get_gas_price(self) -> int:
        """Get current gas price in wei"""
        return self.w3.eth.gas_price
    
    def wei_to_eth(self, wei: int) -> float:
        """Convert wei to ETH"""
        return self.w3.from_wei(wei, 'ether')


# Singleton instance
blockchain_client = None

def get_blockchain_client() -> BlockchainClient:
    """Get or create blockchain client singleton"""
    global blockchain_client
    if blockchain_client is None:
        blockchain_client = BlockchainClient()
    return blockchain_client