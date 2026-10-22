//
// RSU module: Algorithm 3 - aggregation at the RSU.
//
// Collects signed messages from all OBUs inside the aggregation window
// and forwards a single compact aggregate signature |S_agg> to the CSP
// and the TA (Algorithm 4 verification).  The aggregate carries the
// per-signer IDs and the messages, as in the paper's tuple
// {m_1..m_k}, |S_agg>, {ID_1..ID_k}.
//

#include <omnetpp.h>
#include <vector>

using namespace omnetpp;

class RSU : public cSimpleModule
{
  protected:
    virtual void initialize() override;
    virtual void handleMessage(cMessage *msg) override;
    virtual void finish() override;

    double aggWindow = 0.1;
    long sigBytes = 778;
    double verifyTimePerSigner = 0.026e-3;   // 2tq + 2tq + tcmp = 0.026 ms
    bool hardened = false;                   // forward auth registers too
    long authBitsPerSigner = 16;             // 8-qubit register: 2 bits/qubit

    std::vector<cMessage *> queue;           // arrivals in current window
    cMessage *aggTimer = nullptr;
    long receivedCount = 0;
    long aggregateCount = 0;
};

Define_Module(RSU);

void RSU::initialize()
{
    aggWindow = par("aggWindow");
    sigBytes = par("sigBytes");
    verifyTimePerSigner = par("verifyTimePerSigner");
    hardened = par("hardened");
    authBitsPerSigner = par("authBitsPerSigner");
    aggTimer = new cMessage("aggregate");

    // --- visualization only: city street grid (canvas figures) ---
    // Negative zIndex draws the figures *below* the module layer, so the
    // moving cars and the links always stay on top. Two east-west streets
    // (y = 250, y = 450) and two north-south streets (x = 250, x = 650);
    // the RSU tower sits on the central block at (450, 350), off-road.
    cCanvas *canvas = getParentModule()->getCanvas();

    auto addStreet = [canvas](const char *name, double pos, bool horizontal) {
        auto *road = new cRectangleFigure(name);
        road->setBounds(horizontal ? cFigure::Rectangle(0, pos, 900, 14)
                                   : cFigure::Rectangle(pos, 0, 14, 700));
        road->setFillColor(cFigure::Color("#3a3a3a"));
        road->setFilled(true);
        road->setOutlined(false);
        road->setFillOpacity(0.35);
        road->setZIndex(-100);
        canvas->addFigure(road);
        auto *dashes = new cRectangleFigure(name);
        dashes->setBounds(horizontal ? cFigure::Rectangle(0, pos + 6.5, 900, 1)
                                     : cFigure::Rectangle(pos + 6.5, 0, 1, 700));
        dashes->setFillColor(cFigure::Color("white"));
        dashes->setFilled(true);
        dashes->setOutlined(false);
        dashes->setFillOpacity(0.6);
        dashes->setZIndex(-99);
        canvas->addFigure(dashes);
    };
    addStreet("roadH", 243, true);    // centre y = 250 (eastbound)
    addStreet("roadH", 443, true);    // centre y = 450 (westbound)
    addStreet("roadV", 243, false);   // centre x = 250 (southbound)
    addStreet("roadV", 643, false);   // centre x = 650 (northbound)

    // plaza under the TA so the trusted authority stands out among the
    // decorative buildings (submodule labels are hidden for a clean view)
    auto *plaza = new cRectangleFigure("taPlaza");
    plaza->setBounds(cFigure::Rectangle(405, 25, 90, 70));
    plaza->setFillColor(cFigure::Color("#cfe8ff"));
    plaza->setFilled(true);
    plaza->setOutlined(true);
    plaza->setLineColor(cFigure::Color("#7fb3e0"));
    plaza->setFillOpacity(0.6);
    plaza->setZIndex(-98);
    canvas->addFigure(plaza);
}

void RSU::handleMessage(cMessage *msg)
{
    if (msg == aggTimer) {
        // --- Algorithm 3: build |S_agg> = tensor_i |S_i> ---
        int k = (int)queue.size();
        if (k > 0) {
            // compact aggregate: single signature + k IDs + k messages;
            // hardened also carries the k auth registers (2 bits/qubit)
            long aggBytes = sigBytes + 20 * k + 32 * k;
            long authBitsTotal = hardened ? authBitsPerSigner * k : 0;
            long aggBytesOut = (aggBytes * 8 + authBitsTotal + 7) / 8;
            cPacket *agg = new cPacket("aggregate");
            agg->setBitLength(aggBytes * 8 + authBitsTotal);
            agg->setKind(k);                      // number of signers
            agg->setTimestamp(simTime());
            send(agg->dup(), "cspOut");           // -> CSP (logging + verify)
            send(agg, "taAggOut");                // -> TA  (Algorithm 4)

            recordScalar("aggregateSize_bytes", aggBytesOut);
            recordScalar("signersPerAggregate", k);
            if (hardened)
                recordScalar("aggregateAuthBits", authBitsTotal);
            EV << "RSU aggregated " << k << " signatures into "
               << aggBytesOut << " bytes"
               << (hardened ? " (incl. auth registers)" : "") << "\n";
            aggregateCount++;
            for (cMessage *m : queue)
                delete m;
            queue.clear();
        }
        if (!aggTimer->isScheduled())
            scheduleAt(simTime() + aggWindow, aggTimer);
    }
    else if (strcmp(msg->getName(), "signedMsg") == 0) {
        // signed message from an OBU (Algorithm 2)
        queue.push_back(msg->dup());
        receivedCount++;
        delete msg;
        if (!aggTimer->isScheduled())
            scheduleAt(simTime() + aggWindow, aggTimer);
    }
    else {
        delete msg;   // TA key distribution, acks, ...
    }
}

void RSU::finish()
{
    recordScalar("hardened", hardened ? 1 : 0);
    recordScalar("messagesReceived", receivedCount);
    recordScalar("aggregatesCreated", aggregateCount);
    if (aggTimer && aggTimer->isScheduled())
        cancelEvent(aggTimer);
    delete aggTimer;
    for (cMessage *m : queue)
        delete m;
    queue.clear();
}
