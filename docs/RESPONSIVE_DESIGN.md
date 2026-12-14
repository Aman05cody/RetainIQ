# Responsive composition

`site.css` puts desktop text and artwork on separate layers in the same editorial grid. At 680px and below the hero changes to a column with a reserved poster aspect ratio. Navigation becomes a disclosure below 900px. The signaling links and pricing editions flow from three columns to one. Data metrics use bounded columns and cards can wrap their forms.

Use Grid when alignment must work across rows and columns. Use Flexbox for actions or inputs that can wrap along one axis. `clamp()` bounds font and spacing scales. A reserved aspect ratio prevents jumps when art loads. The scroll margin offsets anchored chapters below the sticky navigation.

The width sweep asserts page scroll width at 320, 375, 390, 768, 1024, 1280, 1440, and 1920 CSS pixels. Real-device checks are still valuable for visual jitter from mobile browser chrome and reduced-power modes. Test the narrowest input sets, then compare the mobile and desktop homepage composition.
