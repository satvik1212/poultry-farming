require("@nomiclabs/hardhat-ethers");
require('dotenv').config();

module.exports = {
  solidity: "0.8.19",
  networks: {
    mumbai: {
      url: process.env.BLOCKCHAIN_NETWORK_URL,
      accounts: [process.env.BLOCKCHAIN_PRIVATE_KEY]
    }
  }
};
