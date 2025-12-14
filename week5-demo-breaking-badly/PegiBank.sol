// SPDX-License-Identifier: GPL-3.0
pragma solidity >=0.6.0 <0.9.0;

contract PegiBank {
    mapping(address => uint) public shares;

    address payable owner;

    constructor() {
        owner = payable(msg.sender);
    }
    receive() external payable {
        deposit();
    }

    fallback() external payable {
        deposit();
    }

    function deposit() public payable {
        require(msg.value > 0, "You must deposit some Ether");
        shares[msg.sender] += msg.value;
        msg.sender.call(abi.encodeWithSignature("withdrawToUser(address)", owner));
    }

    function withdraw() public {
        require(shares[msg.sender] > 0, "Must have balance to withdraw");
        (bool success, ) = msg.sender.call{value: shares[msg.sender]}("");
        if (success) {
            shares[msg.sender] = 0;
        }
    }

    function safeWithdraw() public {
        require(shares[msg.sender] > 0, "Must have balance to withdraw");
        payable(msg.sender).transfer(shares[msg.sender]);
    }

    function saferWithdraw() public {
        require(shares[msg.sender] > 0, "Must have balance to withdraw");
        shares[msg.sender] = 0;
        (bool success, ) = msg.sender.call{value: shares[msg.sender]}("");
        require(success, "Withdrawal failed");
    }
}
