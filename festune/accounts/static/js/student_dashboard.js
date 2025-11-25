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
