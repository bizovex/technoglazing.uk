// Everything the site says lives here. Change the words, save, and reload the page.
window.SITE = {
  brand: "Techno Glazing",
  sub: "Ltd",
  title: "Techno Glazing Ltd | Home interior design and build in Leeds",
  // Put your real email and phone here. The enquiry form starts working once email is filled in.
  email: "",
  phone: "+44 7586 332436",
  // The opening: the six steps of the build, in order.
  // "file" is a picture in assets/room (without .jpg). Only the first and the
  // last are needed; the film shows the steps in between.
  // With the build film in assets/film, "from" is the first frame that shows
  // the step (its words appear from that frame on) and "rest" is the frame the
  // film pauses on, which must fall inside the step. Frames count from 1.
  // If the film frames are replaced, check these numbers against them.
  stages: [
    {
      file: "stage-1",
      from: 1,
      rest: 1,
      week: "Start",
      name: "Empty hall",
      title: "Have a space in mind? Let's build it.",
      text: "Home and commercial interiors, planned, designed and built by Techno Glazing Ltd in Leeds.",
      note: "Scroll to watch a room take shape.",
    },
    {
      file: "stage-2",
      from: 5,
      rest: 24,
      week: "Step 1",
      name: "Floor and walls",
      title: "A beautiful foundation begins.",
      text: "Quality flooring and carefully finished walls create the foundation for a beautiful interior.",
    },
    {
      file: "stage-3",
      from: 25,
      rest: 48,
      week: "Step 2",
      name: "Built-ins",
      title: "Designed around your space.",
      text: "Bespoke built-in furniture and elegant storage bring functionality and character to the room.",
    },
    {
      file: "stage-4",
      from: 56,
      rest: 63,
      week: "Step 3",
      name: "Seating",
      title: "Comfort meets contemporary design.",
      text: "Carefully selected furniture transforms the space into a welcoming living environment.",
    },
    {
      file: "stage-5",
      from: 65,
      rest: 75,
      week: "Step 4",
      name: "Lighting",
      title: "The perfect finishing touch.",
      text: "Layered lighting and warm details bring depth, atmosphere and elegance to the interior.",
    },
    {
      file: "stage-6",
      from: 88,
      rest: 91,
      week: "Done",
      name: "Finished",
      title: "A space transformed into something special.",
      text: "Every detail comes together to create a beautiful finished living space.",
      button: "Request a site visit",
    },
  ],

  // Colours shown in the opening until the pictures are in the folder.
  tints: ["#8b8d92", "#7a6247", "#5e4630", "#6b5a48", "#4d3f33", "#2e2620"],

  about: {
    title: "Every great home starts with a plan.",
    text: "At Techno Glazing Ltd, we turn your ideas into beautifully designed, expertly built spaces tailored to how you live. We are based in Leeds, England.",
    picture: "about",
    // The job sheet: a fact on the left, its answer on the right.
    sheet: [
      ["Kitchens, wardrobes, extensions", "Homes"],
      ["Pubs, shops, offices and hotels", "Commercial"],
      ["From floor plan to finished space", "Design and build"],
    ],
  },

  band: {
    title: "Your dream space is closer than you think.",
    text: "Start with a conversation today. Tell us about the space and how you live in it, and we will plan it with you.",
  },

  // Services. "picture" is a file in assets/room.
  residential: [
      { name: "Space planning and interior design", picture: "svc-home", text: "Layouts, storage and light worked out before any work starts." },
      { name: "Full house renovations and refurbishments", picture: "stage-1", text: "Every room taken back and rebuilt to one plan." },
      { name: "Home extensions", picture: "svc-outside", text: "More room for the way you live, joined cleanly to the house." },
      { name: "Kitchen fitting and installation", picture: "svc-kitchen", text: "Cabinets, worktops and appliances fitted around how you cook." },
      { name: "Bespoke wardrobes and storage solutions", picture: "svc-wardrobe", text: "Fitted to your walls and sized to what you own." },
      { name: "TV units and bespoke TV installations", picture: "stage-6", text: "Media walls and units with the cables out of sight." },
      { name: "Wall décor and feature walls", picture: "about", text: "Panelling, texture, paint and lighting that give a room its focus." },
      { name: "Flooring installation", picture: "svc-floor", text: "Wood, laminate and other finishes, laid level and neat." },
      { name: "Partitioning and stud walls", picture: "svc-office", text: "New rooms and dividers where your layout needs them." },
      { name: "Garage conversions and renovations", picture: "svc-garage", text: "Turn a garage into a study, gym or extra living space." },
      { name: "Conservatories", picture: "svc-conservatory", text: "A bright room that opens the house to the garden." },
      { name: "Fencing and outdoor improvements", picture: "svc-fencing", text: "Fencing, patios and outdoor work to finish the property." },
  ],
  commercial: [
      { name: "Complete interior refurbishment", picture: "svc-hotel", text: "The whole interior renewed as one project." },
      { name: "Full commercial fit-outs", picture: "svc-shop", text: "From an empty unit to a space ready to trade, including pubs and supermarkets." },
      { name: "Bespoke counters and bar areas", picture: "svc-pub", text: "Bars, counters and back displays made to fit." },
      { name: "Space planning and layout", picture: "svc-office", text: "Layouts that suit your staff, your customers and your stock." },
      { name: "Ceiling and partitioning", picture: "svc-ceiling", text: "Ceilings and dividing walls that organise the space." },
      { name: "Flooring installation", picture: "svc-floor", text: "Floors chosen for heavy daily use." },
      { name: "Interior decorating and painting", picture: "svc-restaurant", text: "Colour and finish that carry your brand." },
      { name: "Wall décor and feature walls", picture: "about", text: "A backdrop your customers remember." },
      { name: "Lighting and interior finishes", picture: "detail-3", text: "Light and detail that set the mood of the room." },
      { name: "Kitchens and washroom refurbishment", picture: "svc-washroom", text: "Back-of-house kitchens and customer washrooms brought up to date." },
  ],
  venues: [
      { name: "Pubs and bars", picture: "venue-pub", text: "Bar fronts, back bars and seating." },
      { name: "Restaurants and cafés", picture: "venue-restaurant", text: "Dining rooms planned for guests and service." },
      { name: "Supermarkets and retail shops", picture: "svc-shop", text: "Aisles, displays and counters." },
      { name: "Offices and commercial premises", picture: "svc-office", text: "Desks, meeting rooms and partitions." },
      { name: "Hotels and hospitality venues", picture: "svc-hotel", text: "Receptions, lounges and guest areas." },
  ],

  materialsTitle: "What your home is made of.",
  materials: [
    { file: "detail-1", name: "Walnut", text: "Slatted walnut panels and shelves, oiled by hand and fixed without a visible screw." },
    { file: "detail-2", name: "Fabric", text: "Bouclé, linen and wool that are made to be sat on every day, not just looked at." },
    { file: "detail-3", name: "Light", text: "Warm, dimmable light at ceiling, wall and table height, so the room works at any hour." },
  ],

  stepsTitle: "How it goes, from first visit to handover.",
  steps: [
    { title: "We visit and measure", time: "At your site", text: "A designer comes to your home or premises, measures the space and asks how you use it." },
    { title: "You get a plan, a 3D view and a price", time: "After the visit", text: "Your layout planned first, then shown in 3D, with samples to touch and a written price." },
    { title: "We build it", time: "Build stage", text: "Floor, plaster, wall panels and built-in shelves, made to the surveyed sizes." },
    { title: "We furnish and light it", time: "Finish stage", text: "Sofas, lighting, rug, curtains and plants, in that order. Then we clean up." },
  ],

  workTitle: "Living room concepts.",
  work: [
    { file: "home-1", name: "Sea view lounge", text: "Walnut and bouclé, with a sea-facing window" },
    { file: "home-2", name: "Library hall", text: "A double-height room with a library wall" },
    { file: "home-3", name: "Compact room", text: "A compact room in oak and linen" },
  ],

  visit: {
    title: "Start with a site visit.",
    text: "Home or business, tell us about the space, or call us to talk it through.",
    sizeLabel: "What do you need?",
    sizes: [],
  },
};
