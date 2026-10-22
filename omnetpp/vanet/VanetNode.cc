//
// VanetNode (OBU) module: Algorithm 2 - message signing by OBUs.
//
// On receiving the TA's key material (Algorithm 1) the OBU starts
// emitting signed vehicular beacons (speed/location) every msgInterval.
// The signing cost follows the paper's model: 5*tu + 2*tq + tqh = 0.027 ms.
// Hardened mode additionally attaches the 8-qubit auth register (16
// teleported bits, 2 per qubit); its sign cost is set in omnetpp.ini to
// our formula 41*tu + 16*tq + tqh = 0.088 ms.
//

#include <omnetpp.h>
#include <algorithm>
#include <random>

using namespace omnetpp;

class VanetNode : public cSimpleModule
{
  protected:
    virtual void initialize() override;
    virtual void handleMessage(cMessage *msg) override;
    virtual void finish() override;

    bool hasKeys = false;
    double msgInterval = 0.1;
    double signTime = 0.027e-3;   // seconds (0.027 ms)
    long payloadBytes = 128;
    long signatureBytes = 778;    // communication cost, Table 3
    bool hardened = false;        // hardened: attach the 8-qubit auth register
    long authBits = 16;           // teleported register: 2 classical bits/qubit
    long sentCount = 0;
    std::mt19937 rng;

    // visual mobility (display only - does not affect measurements):
    // city grid of 4 one-way streets: 0 east, 1 west, 2 south, 3 north;
    // 0.1 s tick at 40 px/s -> cars visibly drive in the Qtenv GUI
    double mobSpeed = 40;         // px/s (1 px = 1 m at this canvas scale)
    double posX = 0, posY = 0;
    double dirX = 1, dirY = 0;
    cMessage *moveTimer = nullptr;

    void updatePosition()
    {
        char buf[32];
        snprintf(buf, sizeof(buf), "%.1f", posX);
        getDisplayString().setTagArg("p", 0, buf);
        snprintf(buf, sizeof(buf), "%.1f", posY);
        getDisplayString().setTagArg("p", 1, buf);
    }
};

Define_Module(VanetNode);

void VanetNode::initialize()
{
    msgInterval = par("msgInterval");
    signTime = par("signTime");
    payloadBytes = par("payloadBytes");
    signatureBytes = par("signatureBytes");
    hardened = par("hardened");
    authBits = par("authBits");
    hasKeys = par("hasKeys");
    mobSpeed = par("mobSpeed");
    rng.seed(getIndex() + 42);

    // --- place the car on its street (visual mobility, city grid) ---
    // streets: 0 y=250 east, 1 y=450 west, 2 x=250 south, 3 x=650 north
    int street = getIndex() % 4;
    int numObus = getParentModule()->par("numObus");
    int perStreet = std::max(1, (numObus + 3) / 4);
    int slot = getIndex() / 4;
    const char *icon;
    if (street < 2) {   // horizontal street
        posX = 20 + slot * (860.0 / perStreet);
        posY = (street == 0) ? 250 : 450;
        dirX = (street == 0) ? 1 : -1;
        dirY = 0;
        icon = dirX > 0 ? "car" : "carw";   // images: east / west
    }
    else {              // vertical street
        posX = (street == 2) ? 250 : 650;
        posY = 20 + slot * (660.0 / perStreet);
        dirY = (street == 2) ? 1 : -1;
        dirX = 0;
        icon = dirY > 0 ? "cars" : "carn";  // images: south / north
    }
    getDisplayString().setTagArg("i", 0, icon);   // display only
    updatePosition();
    moveTimer = new cMessage("move");
    scheduleAt(simTime() + 0.1, moveTimer);

    if (hasKeys) {
        // start beaconing immediately
        scheduleAt(simTime() + uniform(0, msgInterval), new cMessage("beacon"));
    }
    // else: wait for the TA's key distribution message (Algorithm 1)
}

void VanetNode::handleMessage(cMessage *msg)
{
    if (msg == moveTimer) {
        // visual mobility only: drive along the street, wrap around.
        // tick every 0.1 s at mobSpeed px/s -> clearly visible driving
        posX += dirX * mobSpeed * 0.1;
        posY += dirY * mobSpeed * 0.1;
        if (posX > 900)
            posX -= 900;
        if (posX < 0)
            posX += 900;
        if (posY > 700)
            posY -= 700;
        if (posY < 0)
            posY += 700;
        updatePosition();
        scheduleAt(simTime() + 0.1, moveTimer);
    }
    else if (msg->isSelfMessage() && strcmp(msg->getName(), "beacon") == 0) {
        // --- Algorithm 2: sign the vehicular message ---
        // cost model: 5*tu + 2*tq + tqh = 0.027 ms (0.088 ms hardened)
        cPacket *pkt = new cPacket("signedMsg");
        long bitLen = (payloadBytes + signatureBytes) * 8;
        if (hardened)
            bitLen += authBits;   // 8-qubit auth register rides with the sig
        pkt->setBitLength(bitLen);
        pkt->setTimestamp(simTime());                 // arrival timestamp
        pkt->setKind(1);                              // 1 = signed message
        send(pkt, "signOut");
        sentCount++;
        EV << "OBU-" << getIndex() << " signed message #" << sentCount
           << " (sign cost " << signTime * 1e3 << " ms"
           << (hardened ? ", auth register attached" : "") << ")\n";
        recordScalar("signTime_ms", signTime * 1e3);
        scheduleAt(simTime() + msgInterval, new cMessage("beacon"));
        delete msg;
    }
    else if (strcmp(msg->getName(), "keyDist") == 0) {
        // Algorithm 1: key + entanglement received from the TA
        hasKeys = true;
        cPacket *ack = new cPacket("ack");
        ack->setBitLength(64);
        send(ack, "ackOut");
        scheduleAt(simTime() + uniform(0, msgInterval), new cMessage("beacon"));
        delete msg;
    }
    else {
        delete msg;   // acks etc.
    }
}

void VanetNode::finish()
{
    recordScalar("messagesSent", sentCount);
    recordScalar("hardened", hardened ? 1 : 0);
    if (hardened)
        recordScalar("authBitsPerMsg", authBits);
    // proof of visual mobility: where this car ended up on the street
    recordScalar("posX_final", posX);
    recordScalar("posY_final", posY);
    if (moveTimer) {
        cancelEvent(moveTimer);
        delete moveTimer;
        moveTimer = nullptr;
    }
}
