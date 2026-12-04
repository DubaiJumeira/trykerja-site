// The stop page (card-reminder; the auditor's 16:31Z rulings, decision 7528): the reminder email's "Stop these
// emails" opens https://trykerja.com/stop/#<token>. Nothing happens on page load. After the button, and only then:
// the token is read from the "#" alone and checked to be a uuid before anything is sent; one POST with no
// credentials, its JSON body the token, to the button's data-endpoint (kerja-prod's card-reminder function, the one
// address this page's connect-src allows); then the done line. The token never goes into a query string, the console
// or anywhere else, and a token that isn't a uuid sends nothing. The function answers every token the same.
(function () {
  'use strict';
  var UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
  var button = document.getElementById('stop');
  var done = document.getElementById('stop-done');
  if (!button || !done) return;
  button.addEventListener('click', function () {
    var token = window.location.hash.slice(1).toLowerCase();
    if (!UUID.test(token)) return;
    button.disabled = true;
    fetch(button.getAttribute('data-endpoint'), {
      method: 'POST',
      credentials: 'omit',
      cache: 'no-store',
      referrerPolicy: 'no-referrer',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ stop: token })
    }).then(function (response) {
      if (!response.ok) throw new Error('stop');
      button.hidden = true;
      done.hidden = false;
    }).catch(function () {
      button.disabled = false;
    });
  });
})();
