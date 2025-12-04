// Tabs switching
const tabs = document.querySelectorAll('.tab-btn');
const contents = document.querySelectorAll('.tab-content');

tabs.forEach(tab => {
    tab.addEventListener('click', () => {
        tabs.forEach(t => t.classList.remove('active'));
        tab.classList.add('active');

        const target = tab.dataset.tab;
        contents.forEach(c => {
            c.classList.remove('active');
            if (c.id === target) c.classList.add('active');
        });
    });
});

// Modal handling
const modal = document.getElementById('eventModal');
const modalBody = document.getElementById('modal-body');

function openEventDetail(eventId){
    fetch(`/event-detail/${eventId}/`)
    .then(res => res.text())
    .then(data => {
        modalBody.innerHTML = data;
        modal.style.display = 'block';
    });
}

function closeEventModal(){
    modal.style.display = 'none';
}

// Accept / Decline buttons
function acceptEvent(eventId){
    fetch(`/register-event/${eventId}/?action=accept`)
    .then(res => res.json())
    .then(data => alert(data.message));
}

function declineEvent(eventId){
    fetch(`/register-event/${eventId}/?action=decline`)
    .then(res => res.json())
    .then(data => alert(data.message));
}

/* ----------------------------------------------------
   Update Remaining Seats (works automatically)
------------------------------------------------------ */

function updateRemainingSeats(eventId, participantRemaining, audienceRemaining) {
    const participantField = document.querySelector(`#remaining-participant-${eventId}`);
    const audienceField = document.querySelector(`#remaining-audience-${eventId}`);

    if (participantField) {
        participantField.textContent = participantRemaining;
    }
    if (audienceField) {
        audienceField.textContent = audienceRemaining;
    }
}

// Auto-fetch remaining seats on page load
document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll("[data-event-id]").forEach(card => {
        const eventId = card.dataset.eventId;

        fetch(`/event-remaining/${eventId}/`)
            .then(res => res.json())
            .then(data => {
                updateRemainingSeats(
                    eventId,
                    data.participant_remaining,
                    data.audience_remaining
                );
            });
    });
});
